"""Train precision candidates with per-source recall constraints."""
from train_india import sha, clean, measures, evaluate, threadpool_limits
from genuine_india import generate
import json, joblib, sklearn, sys
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer

base=Path('results/india')
out=Path('results/precision')
models=out/'models'
prev=json.loads((base/'models/validation.json').read_text())

def load(split):
    file=base/(split+'.csv')
    assert sha(file)==prev['hashes'][file.name]
    return pd.read_csv(file,keep_default_na=False)

def parts(split):
    return [g for _,g in load(split).groupby('source')]

def fit():
    models.mkdir(parents=True,exist_ok=False)
    new=generate()
    new.to_csv(out/'genuine.csv',index=False,encoding='utf-8-sig')
    new.text=new.text.map(clean)
    assert new.text.is_unique
    for split in ['train','validation','test']:
        assert set(new.text).isdisjoint(load(split).text)
    train=pd.concat([load('train'),new[load('train').columns]],ignore_index=True)
    train.to_csv(out/'train.csv',index=False)
    val=parts('validation')
    v=TfidfVectorizer(ngram_range=(1,2),max_features=60000,sublinear_tf=True,dtype=np.float32,min_df=2)
    X=v.fit_transform(train.text)
    y=train.fraudulent
    vx=[v.transform(g.text) for g in val]
    targets=[m['confusion_matrix'][1][1] for m in prev['by_source']['logistic'].values()]
    print('Required true positives',targets,flush=True)
    options={}
    best={}
    info=dict(selected='logistic',fictional=False,synthetic_training_rows=1296,sklearn=sklearn.__version__,metrics={},by_source={},options=options,settings={})
    for name,weight,c in [('logistic',w,c) for w,c in [(1,10),(.25,10),(.5,20),(2,20),(.1,10),(1,40)]]+[('forest',1,0)]:
        w=np.where(train.source=='synthetic_genuine',weight,1.)
        for k in [0,1]:
            w[y==k]*=len(y)/(2*w[y==k].sum())
        clf=LogisticRegression(C=c,max_iter=1000,random_state=42) if c else RandomForestClassifier(n_estimators=100,max_depth=50,n_jobs=2,random_state=42)
        clf.fit(X,y,sample_weight=w)
        scores=[clf.predict_proba(x)[:,1] for x in vx]
        # Largest common cutoff retaining the prior fraud count on both validation sets.
        cut=float(min(np.sort(p[g.fraudulent==1])[-t] for p,g,t in zip(scores,val,targets)))
        m={g.source.iloc[0]:evaluate(g.fraudulent,p,cut) for g,p in zip(val,scores)}
        key=str((name,weight,c))
        options[key]=m
        a,b=m.values()
        value=.5*(a['precision']+b['precision'])
        print(key,round(cut,4),[r['confusion_matrix'] for r in m.values()],flush=True)
        if value>best.get(name,-1):
            best[name]=value
            info['metrics'][name]=a
            info['by_source'][name]=m
            info['settings'][name]=key
            joblib.dump(Pipeline([('tfidf',v),('classifier',clf)]),models/(name+'.joblib'),compress=3)
    info['selected']=max(best,key=best.get)
    info['hashes']={p.name:sha(p) for p in [*models.glob('*.joblib'),*out.glob('*.csv')]}
    (models/'validation.json').write_text(json.dumps(info,indent=2))
    print(info['settings'],info['selected'])

def final():
    path=models/'test.json'
    if path.exists(): raise ValueError('Already evaluated')
    info=json.loads((models/'validation.json').read_text())
    test=parts('test')
    results={}
    for key,folder,meta in [('previous',base/'models',prev),('candidate',models,info)]:
        name=meta['selected']
        f=folder/(name+'.joblib')
        assert sha(f)==meta['hashes'][f.name]
        pipe=joblib.load(f)
        results[key]=measures(pipe,test,meta['metrics'][name]['threshold'])
        print(key,[m['confusion_matrix'] for m in results[key].values()])
    path.write_text(json.dumps(results,indent=2))

if __name__=='__main__':
    with threadpool_limits(limits=2):
        if '--final' in sys.argv: final()
        else: fit()
