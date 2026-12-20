"""Local API latency benchmark with consented external checks disabled.

Measurement boundary:
- setup_seconds: cold start + model loading (excluded from per-request check time).
- text / text_te / text_hi / link / image: steady-state local detection request latency
  (excludes human review and opt-in external DNS/RDAP/Who-Dat network calls).
"""
from time import perf_counter
from pathlib import Path
import json, math, statistics
from demo import offers
from tests.client import FixtureClient

MULTILINGUAL_SAMPLES = {
    "text_te": "ఉద్యోగం కావాలంటే ముందుగా 5000 రూపాయలు చెల్లించండి.",
    "text_hi": "नौकरी पाने के लिए पहले 5000 रुपये जमा करें।",
}


def summarize_times(times, failures=0):
    ordered = sorted(times)
    if not ordered:
        return {
            "times": [],
            "total": 0.0,
            "mean": 0.0,
            "median": 0.0,
            "p95": 0.0,
            "max": 0.0,
            "success_count": 0,
            "failure_count": failures,
        }
    p95_idx = min(len(ordered) - 1, max(0, math.ceil(0.95 * len(ordered)) - 1))
    return {
        "times": ordered if len(ordered) == 1 else times,
        "total": round(sum(times), 4),
        "mean": round(statistics.mean(times), 4),
        "median": round(statistics.median(times), 4),
        "p95": round(ordered[p95_idx], 4),
        "max": round(max(times), 4),
        "success_count": len(times),
        "failure_count": failures,
    }


def run():
    start = perf_counter()
    report = {
        "measurement_boundary": (
            "Local detection processing time only (excludes cold startup, human review, "
            "and opt-in external DNS/RDAP/Who-Dat verification)."
        )
    }
    kinds = ("text", "text_te", "text_hi", "link", "image")
    with FixtureClient() as c:
        report["setup_seconds"] = round(perf_counter() - start, 3)
        for kind in kinds:
            times = []
            failures = 0
            for i in range(5):
                t0 = perf_counter()
                try:
                    if kind == "image":
                        ocr = c.post(
                            "/extract/image",
                            content=Path("samples/sample.png").read_bytes(),
                            headers={"Content-Type": "image/png"},
                        )
                        ocr.raise_for_status()
                        body = dict(text=ocr.json()["text"], confirmed=True)
                        route = "/analyze/image"
                    elif kind == "link":
                        body = dict(url="https://example.org/jobs")
                        route = "/analyze/link"
                    elif kind in MULTILINGUAL_SAMPLES:
                        body = dict(text=MULTILINGUAL_SAMPLES[kind])
                        route = "/analyze/text"
                    else:
                        body = dict(text=offers[i % 3][1])
                        route = "/analyze/text"
                    r = c.post(route, json=body)
                    r.raise_for_status()
                    data = r.json()
                    assert data["risk_score"] is not None
                    if kind == "text":
                        assert data["calibrated"]
                    times.append(round(perf_counter() - t0, 4))
                except Exception:
                    failures += 1
            report[kind] = summarize_times(times, failures)
    report["under_three_seconds"] = all(
        report[k]["failure_count"] == 0 and report[k]["max"] < 3 for k in kinds
    )
    print(json.dumps(report, indent=2))
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/latency.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    run()
