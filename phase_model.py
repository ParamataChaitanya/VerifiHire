"""Phase 2 text estimator. Fit meta-model on validation only, freeze before testing."""
from pathlib import Path
import json, math
from functools import lru_cache
D=Path(__file__).resolve().parent/'results'/'phase2'
NAMES=['Text model','Fraud similarity','Legitimate similarity','Message length','Evidence gap','Character model','Payment language','Sensitive request','Reassurance','Money or credentials']

def cues(text):
    import re
    patterns=[
        r"\b(pay|transfer|deposit|upi|remit|charges?|refund\w*|wallet|fee|payment|payable|recharge|advance|rupees|rs\.?|inr|send money)\b|₹",
        r"\b(send|share|enter|tell|provide|give|confirm|read|submit|install|upload)\b.{0,80}\b(bank|credit|otp|pin|password|code|upi|card|account|login|screen|details|aadhaar)\b",
        r"\b(no fee|free of cost|never|not required|do not|no payment|after joining|after you join|no deposit|we cover|company pays|we provide|no charge|no advance|no cost)\b",
        r"\b\d{3,4}\b|\b\d,\d{3}\b|₹\d|otp|password|your pin|my account|personal wallet|my upi"]
    return [min(4,len(re.findall(x,text))) for x in patterns]

def features(model,index,texts):
    char=None
    if isinstance(index,tuple):char,index=index
    import numpy as np
    X=model['tfidf'].transform(texts)
    # Sparse cosine similarity to training rows only. No raw examples returned.
    near=[]
    for matrix in index:
        near.append(np.concatenate([(X[i:i+128]@matrix).max(axis=1).toarray().ravel()
                                    for i in range(0,X.shape[0],128)]))
    cols=[model['classifier'].decision_function(X),*near,
                            np.log1p([len(t.split()) for t in texts]),near[0]-near[1]]
    if char is not None:cols.extend([char.decision_function([t[:4000] for t in texts]),np.array([cues(t) for t in texts])])
    return np.column_stack(cols)

@lru_cache(maxsize=1)
def bundle():
    import joblib
    return joblib.load(D.parent/'phase2b'/'estimator.joblib')

@lru_cache(maxsize=1)
def calibration_slope():
    import hashlib
    folder=D.parent/'phase2b'
    config=folder/'calibration.json'
    if not config.exists():
        return 1.0
    settings=json.loads(config.read_text())
    if hashlib.sha256((folder/'estimator.joblib').read_bytes()).hexdigest()!=settings['estimator_sha256']:
        return 1.0
    return settings['slope']

@lru_cache(maxsize=1)
def reliability():
    import hashlib
    folder=D.parent/'phase2b'
    path=folder/'reliability.json'
    if path.exists():
        cfg=json.loads(path.read_text())
        if cfg['estimator_sha256']==hashlib.sha256((folder/'estimator.joblib').read_bytes()).hexdigest():
            return cfg['knots'],cfg['params']
    return [],[0.,calibration_slope()]

def calibrated_logit(z):
    import numpy as np
    knots,params=reliability()
    edges=[-np.inf,*knots,np.inf]
    return params[0]+sum(a*(np.clip(z,l,h)-np.clip(0.,l,h))
                         for a,l,h in zip(params[1:],edges,edges[1:]))

@lru_cache(maxsize=1)
def coalitions():
    import numpy as np
    n=len(NAMES)
    mask=(np.arange(2**n)[:,None]>>np.arange(n))&1
    weight=np.array([1/(n*math.comb(n-1,i)) for i in range(n)])
    return mask,weight[mask.sum(axis=1).clip(max=n-1)]

def contributions(base,terms):
    # Exact single-reference SHAP for all 1,024 subsets of the ten signals.
    import numpy as np
    knots,params=reliability()
    if not knots:return terms*params[1]
    mask,w=coalitions()
    values=calibrated_logit(base+(mask*terms).sum(axis=1))
    result=[]
    for i in range(len(terms)):
        absent=np.flatnonzero(mask[:,i]==0)
        result.append(w[absent]@(values[absent+(1<<i)]-values[absent]))
    return result

def estimate(text):
    from scipy.special import expit, logit
    from prepare import clean
    model,index,cal,ref,cut=bundle()
    x=features(model,index,[clean(text)])
    base=cal.intercept_[0]+ref@cal.coef_[0]
    terms=contributions(base,(x[0]-ref)*cal.coef_[0])
    prob=float(expit(calibrated_logit(cal.decision_function(x)[0])))
    return dict(probability=prob,probability_score=round(100*prob),threshold=float(expit(calibrated_logit(logit(cut)))),
                base=float(calibrated_logit(base)),shap=dict(zip(NAMES,map(float,terms))))

def train():
    import pandas as pd, numpy as np,joblib,hashlib
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import precision_recall_curve,brier_score_loss
    from sklearn.preprocessing import StandardScaler
    from train import evaluate
    from threadpoolctl import threadpool_limits
    root=D.parent
    stage=D.parent/'phase2b'
    stage.mkdir(exist_ok=False)
    path=root/'precision_guarded'
    def read(folder,name):
        p=folder/name
        expected=json.loads((folder/'models/validation.json').read_text())['hashes'][p.name]
        assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
        return p
    model=joblib.load(read(path,'models/logistic.joblib'))
    data=pd.read_csv(read(path,'train.csv'),keep_default_na=False)
    assert (data.source!='historical').sum()>=150
    index=[model['tfidf'].transform(data.text[data.fraudulent==k]).T.tocsr() for k in (1,0)]
    from sklearn.svm import LinearSVC
    from sklearn.pipeline import make_pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    char=make_pipeline(TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5),min_df=5,
        sublinear_tf=True,dtype=np.float32,max_features=80000),
        LinearSVC(C=3,class_weight="balanced",dual=True,random_state=42))
    # Limit extreme posting length during character extraction.
    char.fit(data.text.str.slice(0,4000),data.fraudulent)
    index=(char,index)
    print("Character model trained",flush=True)
    val=pd.read_csv(read(root/'india','validation.csv'),keep_default_na=False)
    assert set(val.group).isdisjoint(data.group)
    X=features(model,index,val.text.tolist())
    scaler=StandardScaler().fit(X)
    cal=LogisticRegression(C=1,max_iter=500).fit(scaler.transform(X),val.fraudulent)
    cal.coef_/=scaler.scale_
    cal.intercept_-=cal.coef_@scaler.mean_
    s=cal.predict_proba(X)[:,1]
    p,r,t=precision_recall_curve(val.fraudulent,s)
    cut=float(t[np.argmax((2*p*r/(p+r+1e-12))[:-1])])
    # Report group-held-out validation scores before any further test comparison.
    from sklearn.model_selection import StratifiedGroupKFold
    checks={}
    for key,k in [('base',5),('extended',X.shape[1])]:
        cv=np.zeros(len(val))
        for fit,hold in StratifiedGroupKFold(4,shuffle=True,random_state=7).split(X,val.fraudulent,val.group):
            cv[hold]=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)).fit(X[fit,:k],val.fraudulent.iloc[fit]).predict_proba(X[hold,:k])[:,1]
        cp,cr,_=precision_recall_curve(val.fraudulent,cv)
        checks[key]=float(np.max(2*cp*cr/(cp+cr+1e-12)))
    print(checks,flush=True)
    (stage/'selection.json').write_text(json.dumps(checks))
    if checks['extended']<=checks['base']:raise RuntimeError('Validation did not improve. Keep the previous estimator.')
    joblib.dump((model,index,cal,X.mean(axis=0),cut),stage/'estimator.joblib',compress=3)
    print('Frozen threshold',cut,flush=True)
    test=pd.read_csv(read(root/'india','test.csv'),keep_default_na=False)
    assert set(test.group).isdisjoint(set(val.group)|set(data.group))
    results={}
    for name,g in [('overall',test),*test.groupby('source')]:
        x=features(model,index,g.text.tolist())
        scores=cal.predict_proba(x)[:,1]
        y=g.fraudulent.to_numpy()
        m=evaluate(y,scores,cut)
        m['brier']=float(brier_score_loss(y,scores))
        m['bins']=[]
        for i in range(10):
            mask=np.minimum(9,(scores*10).astype(int))==i
            if mask.any():m['bins'].append([int(mask.sum()),float(scores[mask].mean()),float(y[mask].mean())])
        results[name]=m
        print(name,m['f1'],m['confusion_matrix'],flush=True)
    (stage/'metrics.json').write_text(json.dumps(results,indent=2))

if __name__=='__main__':
    from threadpoolctl import threadpool_limits
    import sklearn
    with threadpool_limits(limits=2):train()

