"""Rebuild from the original CSV. Never overwrite an existing experiment."""
import argparse
import hashlib
import json
from pathlib import Path
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from prepare import clean, groups, FIELDS
from train import run


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_refined(source, dest, prior):
    raw = pd.read_csv(source, dtype=str, keep_default_na=False)
    if not raw.fraudulent.isin(["0","1"]).all():
        raise ValueError("Invalid fraud labels")
    df = pd.DataFrame({"text":raw[FIELDS].agg(" ".join,axis=1).map(clean),
                       "description":raw.description.map(clean),
                       "fraudulent":raw.fraudulent.astype(int)})
    audit = dict(source_sha256=digest(source), raw=len(df), raw_fraud=int(df.fraudulent.sum()))
    # Keep original similarity clusters connected even if some bridge rows are dropped.
    prior_files=[prior/f"{k}.csv" for k in ("train","validation","test")]
    if all(f.exists() for f in prior_files):
        old=pd.concat([pd.read_csv(f,keep_default_na=False) for f in prior_files])
        if old.text.is_unique and set(old.text)==set(df.text):
            df["original_group"]=df.text.map(old.set_index("text").group)
    if "original_group" not in df:
        distinct=df.text.drop_duplicates().tolist()
        df["original_group"]=df.text.map(dict(zip(distinct,groups(distinct))))
    df=df.drop_duplicates(["text","fraudulent"]).copy()
    audit["full_repeats_removed"]=len(raw)-len(df)
    df=df[df.description.str.contains(r"\w")].copy()
    audit["missing_descriptions"]=len(raw)-audit["full_repeats_removed"]-len(df)
    conflict=(df.groupby("description").fraudulent.transform("nunique")>1)|(df.groupby("text").fraudulent.transform("nunique")>1)
    audit["conflicting_rows"]=int(conflict.sum())
    df=df[~conflict].copy()
    # One representative per description, retaining the most complete metadata.
    df["length"]=df.text.str.len()
    df=df.sort_values("length",ascending=False,kind="stable").drop_duplicates("description").sort_index().reset_index(drop=True)
    audit["description_repeats_removed"]=len(raw)-audit["full_repeats_removed"]-audit["missing_descriptions"]-audit["conflicting_rows"]-len(df)
    print(audit,flush=True)
    parent=list(range(len(df)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    def unite(ids):
        seen={}
        for i,k in enumerate(ids):
            j=seen.setdefault(k,i)
            parent[root(i)]=root(j)
    unite(df.original_group)
    # Independent near-duplicate screen using just the job description.
    unite(groups(df.description))
    df["group"]=[root(i) for i in range(len(df))]
    df["description_id"]=df.description.map(lambda d: hashlib.sha256(d.encode()).hexdigest())
    cv=StratifiedGroupKFold(5,shuffle=True,random_state=2026)
    for k,(_,idx) in enumerate(cv.split(df,df.fraudulent,df.group)):
        df.loc[idx,"split"]=["test","validation","train","train","train"][k]
    for key in ("group","description_id","text"):
        if df.groupby(key).split.nunique().max()!=1:
            raise ValueError("Cross-split overlap in "+key)
    audit.update(retained=len(df),fraud=int(df.fraudulent.sum()),groups=int(df.group.nunique()),splits={})
    dest.mkdir(parents=True,exist_ok=False)
    for name,part in df.groupby("split"):
        if part.fraudulent.nunique()!=2:
            raise ValueError("One-class split")
        path=dest/(name+".csv")
        part[["text","fraudulent","group","description_id"]].to_csv(path,index=False)
        audit["splits"][name]=dict(rows=len(part),fraud=int(part.fraudulent.sum()),sha256=digest(path))
    (dest/"audit.json").write_text(json.dumps(audit,indent=2))
    print(audit,flush=True)



def finalize(folder):
    audit=json.loads((folder/"audit.json").read_text())
    seen={col:set() for col in ("description_id","group","text")}
    for name,info in audit["splits"].items():
        path=folder/(name+".csv")
        if digest(path)!=info["sha256"]:
            raise ValueError("Split contents changed")
        data=pd.read_csv(path,keep_default_na=False)
        for key,values in seen.items():
            if values.intersection(data[key]):
                raise ValueError("Cross-split overlap: "+key)
            values.update(data[key])
    report=run(folder,final=True)
    manifest={p.name:digest(p) for p in (folder/"models").glob("*.joblib")}
    (folder/"model_hashes.json").write_text(json.dumps(manifest,indent=2))
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path,nargs="?")
    parser.add_argument("--out",type=Path,default=Path("results/refined"))
    parser.add_argument("--final",action="store_true")
    args=parser.parse_args()
    if args.final:
        print(json.dumps(finalize(args.out),indent=2))
    else:
        if args.out.exists() or not args.source:
            parser.error("Supply a source CSV and choose a fresh directory with --out")
        prepare_refined(args.source,args.out,Path("results/local"))
        print(json.dumps(run(args.out),indent=2),flush=True)
