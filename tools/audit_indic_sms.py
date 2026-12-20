"""Optional independent synthetic challenge. Only aggregate results are retained."""
import csv,hashlib,io,json,collections
import httpx
from train_indic import read,metrics,ROOT
from indic import normalize,detect
from analyze import analyze
from difflib import SequenceMatcher
import re

url="https://huggingface.co/datasets/Ridham115/indian-scam-sms-synthetic-audited/resolve/main/data/synthetic_audited.csv"
response=httpx.get(url,timeout=40,follow_redirects=True)
response.raise_for_status()
if hashlib.sha256(response.content).hexdigest()!="45bde5f156a1a42698bab209e32bcd41b3639013d772f644cc3208ed39fb61e2":
    raise RuntimeError("Dataset changed. Inspect the new labels and license before evaluation.")
rows=list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
jobs=[r for r in rows if r["topic"]=="job_offer"]
assert all(r['label'] in ('safe','scam') for r in jobs)
def key(x):
    return re.sub(r'\d+','0',normalize(x))

train,_=read()
seen=collections.defaultdict(list)
for x in train.text:
    x=key(x)
    seen[len(x)].append(x)
def near(text):
    sm=SequenceMatcher(None,"",text,autojunk=False)
    for n in range(int(.73*len(text)),int(1.37*len(text))+1):
        for s in seen.get(n,[]):
            sm.set_seq1(s)
            if sm.quick_ratio()>=.85 and sm.ratio()>=.85:return True
    return False
out=dict(url=url,sha256=hashlib.sha256(response.content).hexdigest(),rows=len(rows),jobs=len(jobs),
         duplicate_text=len(rows)-len(set(r["text"] for r in rows)),missing=sum(not r[k] for r in rows for k in ("text","label","language","topic")),
         all_labels=collections.Counter(r["label"] for r in rows),job_labels=collections.Counter(r["label"] for r in jobs),
         audit_actions=collections.Counter(r["audit_action"] for r in jobs),results={})
parts=collections.defaultdict(list)
for r in jobs:
    x=key(r["text"])
    if not x or near(x):continue
    seen[len(x)].append(x)
    if r["language"] not in ("en","hi","hinglish","te_en"):continue
    parts[r["language"]].append(r)
for lang,part in parts.items():
    reports=[analyze(r["text"],use_model=True) for r in part]
    out["results"][lang]=dict(review=metrics([r["label"]=="scam" for r in part],[r["risk_level"] in ("High","Medium") for r in reports]),
                 routing=collections.Counter(r["detected_language"] for r in reports),
                 abstained=sum(r["risk_level"]=="Insufficient evidence" for r in reports))
print(json.dumps(out))
(ROOT/"evidence/indic_sms.json").write_text(json.dumps(out,indent=2))
