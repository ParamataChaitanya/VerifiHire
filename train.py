"""CPU-only model comparison. Test evaluation is a separate, one-time step."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             precision_recall_curve, roc_auc_score)
from sklearn.pipeline import Pipeline


def read_split(folder, name):
    frame = pd.read_csv(folder / (name + ".csv"), keep_default_na=False)
    if set(frame.fraudulent) != {0, 1} or frame.text.str.strip().eq("").any():
        raise ValueError(f"Check {name}: need both binary labels and nonempty text.")
    return frame


def check_overlap(a, b):
    for field in ["text", "group"]:
        if set(a[field]).intersection(b[field]):
            raise ValueError(f"Leakage detected in {field}. Re-run prepare.py.")


def threshold(y, scores):
    # F2 gives more importance to catching fraud while still penalising false alarms.
    p, r, cuts = precision_recall_curve(y, scores)
    p, r = p[:-1], r[:-1]
    f2 = 5*p*r / np.maximum(4*p+r, 1e-15)
    return float(cuts[np.argmax(f2)])


def evaluate(y, scores, cut):
    cm = confusion_matrix(y, scores >= cut, labels=[0, 1])
    tn, fp, fn, tp = map(int, cm.ravel())
    return dict(threshold=cut, precision=tp/max(tp+fp, 1), recall=tp/(tp+fn),
                f1=2*tp/(2*tp+fp+fn), f2=5*tp/(5*tp+fp+4*fn),
                roc_auc=float(roc_auc_score(y, scores)),
                average_precision=float(average_precision_score(y, scores)),
                confusion_matrix=cm.tolist())


def choose(metrics):
    lr, rf = metrics["logistic"], metrics["forest"]
    if rf["f2"] > lr["f2"] + 0.01:
        return "forest"
    return "logistic"


def run(folder, demo=False, final=False):
    dest = folder / "models"
    dest.mkdir(exist_ok=True)
    report = dest / "validation.json"
    test_report = dest / "test.json"
    if test_report.exists():
        raise ValueError("Final test already recorded. Keep the holdout closed.")
    train = read_split(folder, "train")
    val = read_split(folder, "validation")
    check_overlap(train, val)
    # Record split identities so a regenerated dataset cannot silently change validation.
    signature = joblib.hash((train, val))
    if final:
        info = json.loads(report.read_text())
        if signature != info["split_id"] or info["fictional"] != demo:
            raise ValueError("Training or validation data changed. Stop and review.")
        test = read_split(folder, "test")
        check_overlap(train, test)
        check_overlap(val, test)
        winner = info["selected"]
        # Only load artifacts generated locally by this program.
        model = joblib.load(dest / (winner + ".joblib"))
        scores = model.predict_proba(test.text)[:, 1]
        result = evaluate(test.fraudulent, scores, info["metrics"][winner]["threshold"])
        info = dict(fictional=demo, selected=winner, test=result)
        test_report.write_text(json.dumps(info, indent=2))
        return info

    candidates = {
        "logistic": LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42),
        "forest": RandomForestClassifier(n_estimators=80, max_depth=40, n_jobs=2,
                                         class_weight="balanced", random_state=42)
    }
    metrics = {}
    for name, clf in candidates.items():
        # Keep the sparse matrix throughout. No vocabulary fitting on validation or test.
        model = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2),
                          max_features=30000, sublinear_tf=True, dtype=np.float32)),
                          ("classifier", clf)])
        model.fit(train.text, train.fraudulent)
        scores = model.predict_proba(val.text)[:, 1]
        metrics[name] = evaluate(val.fraudulent, scores, threshold(val.fraudulent, scores))
        joblib.dump(model, dest / (name + ".joblib"), compress=3)
    info = dict(fictional=demo, selected=choose(metrics), metrics=metrics,
                sklearn=sklearn.__version__, split_id=signature)
    report.write_text(json.dumps(info, indent=2))
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--demo", action="store_true")
    modes.add_argument("--local", action="store_true")
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    folder = Path("results") / ("FICTIONAL" if args.demo else "local")
    if args.demo:
        print("FICTIONAL fixtures only. Never use these models for real offers.")
    try:
        print(json.dumps(run(folder, args.demo, args.final), indent=2))
    except (FileNotFoundError, ValueError) as err:
        parser.error(f"{err} Prepare splits first and run validation before --final.")
