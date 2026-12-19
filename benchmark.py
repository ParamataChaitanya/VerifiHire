"""Local API latency with consented checks off. Excludes user corrections."""
from time import perf_counter
from pathlib import Path
import json,statistics
from demo import offers
from tests.client import FixtureClient

def run():
    start=perf_counter()
    report={}
    with FixtureClient() as c:
        report["setup_seconds"]=round(perf_counter()-start,3)
        for kind in ("text","link","image"):
            times=[]
            for i in range(5):
                start=perf_counter()
                if kind=="image":
                    ocr=c.post("/extract/image",content=Path("samples/sample.png").read_bytes(),headers={"Content-Type":"image/png"})
                    ocr.raise_for_status()
                    body=dict(text=ocr.json()["text"],confirmed=True)
                elif kind=="link":body=dict(url="https://example.org/jobs")
                else:body=dict(text=offers[i%3][1])
                r=c.post("/analyze/"+kind,json=body)
                r.raise_for_status()
                assert r.json()["risk_score"] is not None
                if kind!="link":assert r.json()["calibrated"]
                times.append(round(perf_counter()-start,4))
            report[kind]={"times":times,"max":max(times),"median":statistics.median(times)}
    report["under_three_seconds"]=all(report[k]["max"]<3 for k in ("text","link","image"))
    print(json.dumps(report,indent=2))
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/latency.json").write_text(json.dumps(report,indent=2))
    return report
if __name__=="__main__":run()

