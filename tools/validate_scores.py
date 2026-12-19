"""Independent provenance audit and validation-only choice of probability scaling."""
from pathlib import Path
import sys, json, hashlib, csv
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss,log_loss
from scipy.special import expit,logit
from scipy.optimize import minimize_scalar
from threadpoolctl import threadpool_limits
from prepare import clean,FIELDS
from phase_model import bundle,features
from train import evaluate

def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(split):
    folder=ROOT/'results'/('precision_guarded' if split=='train' else 'india')
    path=folder/(split+'.csv')
    assert digest(path)==json.loads((folder/'models/validation.json').read_text())['hashes'][path.name]
    return rows(path)
def audit():
    csv.field_size_limit(1000000)
    raw=ROOT.parent/'dataset/fake_job_postings.csv'
    source=digest(raw)
    assert source==json.loads((ROOT/'results/refined/audit.json').read_text())['source_sha256']
    india={clean(' '.join(r[k] for k in FIELDS)) for r in rows(raw) if r['location'].startswith('IN,')}
    report={'source_sha256':source,'criterion':'Cleaned posting matches a source row with location beginning IN, and historical source flag.'}
    model,index,cal,ref,cut=bundle()
    groups=set()
    splits={}
    for split in ['train','validation','test']:
        data=read(split)
        here={d['group'] for d in data}
        assert groups.isdisjoint(here)
        groups.update(here)
        mask=np.array([d['source']=='historical' and d['text'] in india for d in data])
        y=np.array([int(d['fraudulent']) for d in data])
        report[split]=dict(rows=len(data),india_historical=int(mask.sum()),india_fraud=int(y[mask].sum()),synthetic=sum(d['source']!='historical' for d in data))
        splits[split]=data,mask,y
        print(split,report[split],flush=True)
    data,_,y=splits['validation']
    X=features(model,index,[r['text'] for r in data])
    oof=np.zeros(len(y))
    for a,b in StratifiedGroupKFold(4,shuffle=True,random_state=7).split(X,y,[r['group'] for r in data]):
        pipe=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)).fit(X[a],y[a])
        oof[b]=pipe.decision_function(X[b])
    # Optimize a positive slope on validation OOF logits, preserving rank.
    def loss(k):return log_loss(y,expit(oof*k))
    k=float(minimize_scalar(loss,bounds=(.5,1.5),method='bounded').x)
    if brier_score_loss(y,expit(oof*k))>brier_score_loss(y,expit(oof)):k=1.
    report['fit']=dict(slope=k,cutoff=float(expit(k*logit(cut))),oof_logloss_before=loss(1),oof_logloss_after=loss(k),
        estimator_sha256=digest(ROOT/'results/phase2b/estimator.joblib'))
    print('Locked validation scaler',report['fit'],flush=True)
    data,mask,y=splits['test']
    X=features(model,index,[r['text'] for r in data])
    z=cal.decision_function(X)
    from phase_model import calibrated_logit
    report['fit']['legacy_slope']=report['fit'].pop('slope')
    report['fit']['cutoff']=float(expit(calibrated_logit(logit(cut))))
    scores=expit(calibrated_logit(z))
    for label,probs in [('previous',expit(z*k)),('current',scores)]:
        report[label]={'log_loss':float(log_loss(y,probs)),
            'brier':float(brier_score_loss(y,probs)),
            'ece10':float(sum(abs((probs-y)[np.minimum((probs*10).astype(int),9)==i].sum()) for i in range(10))/len(y))}

    assert np.array_equal(scores>=report['fit']['cutoff'],expit(z)>=cut)
    for name,select in [('pooled',np.ones(len(y),bool)),('historical_india',mask),('historical',np.array([r['source']=='historical' for r in data])),('synthetic_india',np.array([r['source']!='historical' for r in data]))]:
        m=evaluate(y[select],scores[select],report['fit']['cutoff'])
        m['brier']=float(brier_score_loss(y[select],scores[select]))
        m['brier_prior']=float(brier_score_loss(y[select],expit(z[select])))
        report[name]=m
        print(name,m['confusion_matrix'],m['brier'],flush=True)
    bins=[]
    for lo,hi in [(i/10,(i+1)/10) for i in range(10)]+[(.75,.85)]:
        ids=(scores>=lo)&(scores<hi if hi<1 else scores<=hi)
        if ids.any():bins.append(dict(low=lo,high=hi,n=int(ids.sum()),mean=float(scores[ids].mean()),observed=float(y[ids].mean())))
    report['calibration_bins']=bins
    print(bins[-1])
    (ROOT/'evidence/validation_audit.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    with threadpool_limits(limits=2):audit()
