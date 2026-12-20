"""Local risk report. Only trusted backend code should supply verification results."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DISCLAIMER = "This assessment cannot prove fraud or confirm legitimacy. Verify the offer independently."


from functools import lru_cache


@lru_cache(maxsize=1)
def load_rules():
    return json.loads((ROOT / "rules.json").read_text(encoding="utf-8-sig"))


def configured():
    return (ROOT / "results/local/models/validation.json").is_file()


@lru_cache(maxsize=1)
def load_model():
    # Explicit opt-in. Never read models from the fictional directory.
    folder = ROOT / "results/local/models"
    meta = json.loads((folder / "validation.json").read_text())
    name = meta["selected"]
    if meta.get("fictional") is not False or name not in ("logistic", "forest"):
        raise ValueError("Invalid model metadata")
    import joblib
    from prepare import clean
    model = joblib.load(folder / (name + ".joblib"))
    vectorizer = model["tfidf"]
    return model, name, vectorizer.get_feature_names_out(), meta["metrics"][name]["threshold"]


def predict(text):
    from prepare import clean
    model, name, words, _ = load_model()
    row = model["tfidf"].transform([clean(text)])
    if not row.nnz:
        raise ValueError("No known terms")
    clf = model["classifier"]
    terms = []
    if name == "logistic":

        weights = row.data * clf.coef_[0, row.indices]
        terms = [{"term": str(words[i]), "contribution": round(float(w), 6)}
                 for w, i in sorted(zip(weights, row.indices), reverse=True)[:5] if w > 0]
    return float(clf.predict_proba(row)[0, 1]), terms


def fuse(points, probability, strong, cfg):
    medium, high = cfg["medium"], cfg["high"]
    score, conflict = points, False
    if probability is not None:
        ml = probability * 100
        score = round(cfg["ml_weight"] * ml + (1-cfg["ml_weight"]) * points)
        conflict = (ml >= high and points < medium) or (points >= high and ml < medium)
        if conflict:
            score = max(score, medium)
    if strong:
        score = max(score, high)
    return score, "High" if score >= high else "Medium" if score >= medium else "Low", conflict


def analyze(text, *, company="", email="", website="", monthly_inr=None,
            checks=(), input_type="text", use_model=False):
    cfg = load_rules()
    t = " ".join(text.lower().replace("’", "'").split())
    if not re.search(r"\w", t) and not website:
        raise ValueError("Supply offer text or a website.")
    import indic
    language=indic.detect(text)
    regional=indic.supported(language)
    hits, warnings = {}, []


    def flag(key):
        weight, reason, action = cfg["rules"][key]
        if weight > 0:
            hits[key] = dict(id=key, weight=weight, description=reason, action=action)

    if regional:
        for key in sorted(indic.signals(text,cfg["monthly_inr"])):
            flag(key)
        warnings.append("Experimental multilingual estimate. Regional examples are synthetic. Review the original wording.")
    elif language=="unknown" and t:
        warnings.append("Input language uncertain. Check the original wording.")

    # Check individual clauses so a denial cannot suppress a later demand.
    for clause in re.split(r"[.!?;।]|\b(?:but|however)\b", t):
        clause = re.sub(r"\bno (?:prior )?experience(?: required)?", "", clause)
        if regional and indic.negated(clause):
            continue
        if re.search(r"\b(?:never|no|not|don't|won't|avoid|beware|without)\b", clause):
            continue
        if not re.search(r"\b(?:direct deposit|we pay|we will pay)\b", clause) and re.search(r"\b(?:pay|send|transfer|submit|remit)\b.{0,45}\b(?:fees?|deposit|payment|advance)\b|\b(?:registration|processing|training|application|security) (?:fees?|deposit)\s+(?:is )?(?:mandatory|required|payable)|\bpay\s*(?:rs|inr|₹|[$])\s*\d+.{0,40}\b(?:confirm|reserve|secure|register|join)\b", clause):
            flag("payment")
        if re.search(r"\b(?:share|send|provide|submit|upload)\b.{0,45}\b(?:aadhaar|aadhar|pan card|passport|bank details|bank account|otp|id proof)\b", clause):
            if not re.search(r"after (?:joining|onboarding|hiring)", clause):
                flag("sensitive")
    if re.search(r"\b(?:immediately|urgent|act now|today only|within \d+ (?:hours?|minutes?))\b", t):
        flag("urgency")
    if re.search(r"\b(?:(?:whatsapp|telegram) only|only (?:via |on |through )?(?:whatsapp|telegram))\b", t):
        flag("chat_only")
    if t and len(t.split()) < 15:
        flag("vague")
    if t and not (company.strip() or website.strip()):
        flag("missing_company")
    if len(set(re.findall(r"\b(?:recieve|congratultions|oppurtunity|immediatly|regestration|salery|interveiw|compny)\b", t))) >= 3:
        flag("spelling")
    match = re.search(r"(?:₹|inr|rs\.?)\s*([\d,]+)\s*(?:per |/\s*)month\b", t)
    if monthly_inr is None and match and match[1].replace(",", "").isdigit():
        monthly_inr = int(match[1].replace(",", ""))
    if re.search(r"\bintern(?:ship)?\b", t) and monthly_inr and monthly_inr > cfg["monthly_inr"]:
        flag("pay")
    address = re.search(r"@([a-z0-9.-]+)", email.lower() or t)
    if address:
        domain = address[1].rstrip(".")
        host = urlsplit(website if "://" in website else "//"+website).hostname or ""
        host = host.removeprefix("www.").rstrip(".")
        if domain in {"gmail.com","yahoo.com","outlook.com","hotmail.com"}:
            flag("free_email")
        elif host and domain != host and not (domain.endswith("."+host) or host.endswith("."+domain)):
            flag("mismatch")

    checks = list(checks)
    for check in checks:
        key, status = check["check_name"], check["status"]
        if status == "UNKNOWN":
            warnings.append(f"{key} unavailable. No points added.")
        elif status == "WARNING" and key in {"http_url","userinfo","ip_url","complex_host","short_url","tld","path"}:
            flag(key)
        elif (key, status) in {("malicious_url","FAIL"), ("recent_domain","WARNING"),
                               ("lookalike","WARNING"), ("mismatch","FAIL")}:
            flag(key)
    if not checks:
        warnings.append("No live verification performed.")
    probability, terms = None, []
    cutoff = 0.5 if regional else 1
    if use_model and len(t.split()) >= (3 if regional else 5) and not (
            language=="unknown" and any(ord(c)>127 and c.isalpha() for c in t)):

        try:
            if regional:
                probability, terms = indic.predict(text)
            else:
                probability, terms = predict(text)
                cutoff=load_model()[3]
        except Exception as error:
            warnings.append(f"Model unavailable ({type(error).__name__}).")
    if probability is None:
        warnings.append("Rules only. No ML estimate.")
    points = min(100, sum(h["weight"] for h in hits.values()))
    score, level, conflict = fuse(points, probability, bool({"payment","malicious_url"} & hits.keys()), cfg)
    # Preserve the review threshold even when the weighted average dilutes a signal.
    if probability is not None and use_model and configured() and (probability >= cutoff or points >= cfg["medium"]) and score < cfg["medium"]:
        score, level = cfg["medium"], "Medium"
        warnings.append("A model or rule threshold was reached. Review manually.")
    if conflict:
        warnings.append("Model and rules disagree. Review the offer manually.")
    if input_type != "link" and (len(t.split()) < 5 or language=="unknown") and not hits.keys() - {"vague","missing_company"} and probability is None:
        level, score = "Insufficient evidence", None
        warnings.append("Provide the full offer before drawing conclusions.")
    flags = sorted(hits.values(), key=lambda h: -h["weight"])
    reasons = " ".join(h["description"] for h in flags[:3]) or "No configured rule matched."
    if probability is not None:
        reasons += f" The model estimate was {probability:.0%} before combining signals."
    estimate_data = None
    if probability is not None and not regional:
        try:
            from phase_model import estimate
            estimate_data=estimate(t)
        except Exception:
            warnings.append("Calibrated estimate unavailable.")
    # Exact two-player interventional SHAP for the final action score.
    # Missing rules = 0 points. Missing text evidence = zero model signal
    # in hybrid mode, preserving the same blend and all policy overrides.

    def value(with_text,with_rules):
        p=(probability if with_text else 0.) if probability is not None else None
        r=points if with_rules else 0
        z=fuse(r,p,with_rules and bool({"payment","malicious_url"} & hits.keys()),cfg)[0]
        if p is not None and (p>=cutoff or r>=cfg["medium"]):
            z=max(z,cfg["medium"])
        return z
    explanation_shap={}
    if score is not None:
        a,b=value(True,False),value(False,True)
        explanation_shap={"model":(a+score-b)/2,"rules":(b+score-a)/2}
    if input_type=="link" and not t:
        warnings.append("URL signals only. A low score does not establish safety.")
    return dict(detected_language=language, model_family=("multilingual" if regional else "english") if probability is not None else "rules",shap_points=explanation_shap,calibrated=estimate_data,
                reporting_links=["https://cybercrime.gov.in/Webform/Index.aspx","https://cybercrime.gov.in/Webform/cyber_suspect.aspx"],
                input_type=input_type, risk_score=score, risk_level=level,
                rule_score=points, ml_probability=probability, top_terms=terms,
                conflict_detected=conflict, triggered_rules=flags, explanation=reasons,
                recommended_actions=[action for action in dict.fromkeys(h["action"] for h in flags[:4])] or ["Verify the opening on the employer’s official careers page."],
                live_verification=checks, warnings=warnings, disclaimer=DISCLAIMER)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("text", nargs="?")
    for field in ["company","website","email"]:
        parser.add_argument("--"+field, default="")
    parser.add_argument("--monthly-inr", type=int)
    parser.add_argument("--use-model", action="store_true")
    args = parser.parse_args()
    if not args.text:
        args.text = input("Paste one line of offer text: ")
    try:
        print(json.dumps(analyze(**vars(args)), indent=2))
    except ValueError as error:
        parser.error(str(error))

@lru_cache(maxsize=1)
def warm():
    try:
        from image_adapter import prepare_ocr
        prepare_ocr()
        load_model()
        from phase_model import bundle, calibration_slope
        bundle()
        calibration_slope()
        return True
    except Exception:
        return False
