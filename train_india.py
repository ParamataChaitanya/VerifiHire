"""CPU-only augmentation experiment. Test metrics are collected after selection."""
import json, hashlib
from pathlib import Path
import pandas as pd
import numpy as np
import joblib, sklearn
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import precision_recall_curve
from threadpoolctl import threadpool_limits
from train import evaluate
from prepare import clean
from india_examples import generate

base=Path("results/refined")
out=Path("results/india")
models=out/"models"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build():
    samples=generate()
    assert samples.groupby("scenario").split.nunique().max()==1
    assert samples.text.map(clean).is_unique
    samples.to_csv(out/"india.csv",index=False,encoding="utf-8-sig")
    audit=json.loads((base/"audit.json").read_text())
    seen=set()
    for split in ["train","validation","test"]:
        path=base/(split+".csv")
        assert sha(path)==audit["splits"][split]["sha256"]
        old=pd.read_csv(path,keep_default_na=False)
        old["source"]="historical"
        old["group"]="hist-"+old.group.astype(str)
        new=samples[samples.split==split].copy()
        new["text"]=new.text.map(clean)
        new["group"]="india-"+new.scenario
        cols=["text","fraudulent","group","source"]
        both=pd.concat([old[cols],new[cols]],ignore_index=True)
        for key in ["text","group"]:
            ids={(key,x) for x in both[key]}
            assert not seen.intersection(ids)
            seen.update(ids)
        both.to_csv(out/(split+".csv"),index=False)

def parts(split):
    data=pd.read_csv(out/(split+".csv"),keep_default_na=False)
    return [part for _,part in data.groupby("source",sort=True)]

def measures(model,parts,cut):
    return {d.source.iloc[0]:evaluate(d.fraudulent,model.predict_proba(d.text)[:,1],cut) for d in parts}

def select_cut(clf,x,y):
    # Historical validation sets the operating point. Prioritise recall, then
    # maximise F1 among thresholds reaching 80% recall and reasonable precision.
    scores=clf.predict_proba(x)[:,1]
    p,r,cuts=precision_recall_curve(y,scores)
    p,r=p[:-1],r[:-1]
    f1=2*p*r/np.maximum(p+r,1e-12)
    feasible=(r>=.80)&(p>=.60)
    if feasible.any():
        return float(cuts[np.argmax(np.where(feasible,f1,-1))])
    return float(cuts[np.argmax(5*p*r/np.maximum(4*p+r,1e-12))])

def fit():
    models.mkdir(parents=True,exist_ok=False)
    build()
    h,s=parts("train")
    allrows=pd.concat([h,s],ignore_index=True)
    val=parts("validation")
    metrics={}
    options={}
    def quality(m):
        a,b=m.values()
        return .85*a["f2"]+.15*b["f2"]
    for name,n,weight,reg in [("logistic",30000,.25,1),("logistic",60000,.5,3),("logistic",60000,1,10),("forest",30000,.5,1)]:
        v=TfidfVectorizer(ngram_range=(1,2),max_features=n,sublinear_tf=True,dtype=np.float32,min_df=2)
        x=v.fit_transform(allrows.text)
        y=allrows.fraudulent
        w=np.where(allrows.source=="historical",1.,weight)
        # Balance both classes after downweighting templated rows.
        for label in [0,1]:
            w[y==label]*=len(y)/(2*w[y==label].sum())
        clf=(LogisticRegression(C=reg,max_iter=1000,random_state=42) if name=="logistic" else
             RandomForestClassifier(n_estimators=100,max_depth=50,n_jobs=2,random_state=42))
        clf.fit(x,y,sample_weight=w)
        pipeline=Pipeline([("tfidf",v),("classifier",clf)])
        cut=select_cut(clf,v.transform(val[0].text),val[0].fraudulent)
        m=measures(pipeline,val,cut)
        print(name,n,weight,[(round(a["precision"],3),round(a["recall"],3)) for a in m.values()],flush=True)
        options[str((name,n,weight,reg))]=m
        if name not in metrics or quality(m)>quality(metrics[name]):
            metrics[name]=m
            joblib.dump(pipeline,models/(name+".joblib"),compress=3)
    winner="forest" if quality(metrics["forest"])>quality(metrics["logistic"])+.01 else "logistic"
    info=dict(selected=winner,fictional=False,synthetic_training_rows=len(s),sklearn=sklearn.__version__,
              metrics={name:m["historical"] for name,m in metrics.items()},by_source=metrics,options=options,
              hashes={f.name:sha(f) for f in [*out.glob("*.csv"),*models.glob("*.joblib")]})
    (models/"validation.json").write_text(json.dumps(info,indent=2))
    print(winner)

def final():
    path=models/"test.json"
    if path.exists():raise ValueError("Already evaluated")
    meta=json.loads((models/"validation.json").read_text())
    for f,digest in meta["hashes"].items():
        assert digest==sha((models if f.endswith(".joblib") else out)/f)
    test=parts("test")
    results={}
    for key,folder,name in [("refined",base/"models","logistic"),("augmented",models,meta["selected"])]:
        desc=json.loads((folder/"validation.json").read_text())
        model=joblib.load(folder/(name+".joblib"))
        assert list(model.classes_)==[0,1] and model["classifier"].n_features_in_==len(model["tfidf"].vocabulary_)
        results[key]=measures(model,test,desc["metrics"][name]["threshold"])
    path.write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))

if __name__=="__main__":
    import sys
    with threadpool_limits(limits=2):
        if "--final" in sys.argv:final()
        else:fit()
