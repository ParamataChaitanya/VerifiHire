"""Select a monotone logit transform on development predictions only."""
import sys, json, hashlib
from pathlib import Path
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize
from threadpoolctl import threadpool_limits

def design(z, knots):
    # Piecewise linear log odds, with a positive slope on every interval.
    edges = [-np.inf, *knots, np.inf]
    return np.column_stack([np.ones_like(z)] + [
        np.clip(z,l,h)-np.clip(0.,l,h) for l,h in zip(edges,edges[1:])])

def fit(X,y,w):
    prior=np.ones(X.shape[1])
    prior[0]=0
    def objective(v):
        s=X@v
        loss=w@(np.logaddexp(0,s)-y*s)+2*np.sum((v-prior)**2)
        return loss,X.T@(w*(expit(s)-y))+4*(v-prior)
    result=minimize(objective,prior,jac=True,bounds=[(None,None)]+[(.05,5)]*(len(prior)-1))
    if not result.success:raise ValueError(result.message)
    return result.x

def run(path):
    folder=Path(__file__).resolve().parents[1]/'results/phase2b'
    old=json.loads((folder/'calibration.json').read_text())
    assert hashlib.sha256((folder/'estimator.joblib').read_bytes()).hexdigest()==old['estimator_sha256']
    data=np.load(path,allow_pickle=False)
    z,y,f,source=[data[k] for k in ('z','y','fold','source')]
    assert np.isfinite(z).all() and set(f)==set(range(4))
    # Match validation's source mix, without the extra benign augmentation.
    hist=source=='historical'
    w=np.zeros(len(y))
    for mask,n in [(hist,2917),(~hist&(y==0),96),(~hist&(y==1),96)]:
        w[mask]=len(y)*n/(3109*mask.sum())
    records={}
    for name,knots in [('previous',[]),('platt',[]),('two',[0]),('four',[-3,0,3]),('eight',[-6,-4,-2,0,2,4,6])]:
        X=design(z,knots)
        pred=z*old['slope']
        if name!='previous':
            for i in range(4):
                a=f!=i
                pred[~a]=X[~a]@fit(X[a],y[a],w[a])
        p=expit(pred)
        near=(p>=.75)&(p<.85)
        records[name]=dict(knots=knots,logloss=float(np.average(np.logaddexp(0,pred)-y*pred,weights=w)),
            brier=float(np.average((p-y)**2,weights=w)),near_n=int(near.sum()),near_fraud=int(y[near].sum()))
    best=min(records,key=lambda k:records[k]['logloss'])
    knots=records[best]['knots']
    params=fit(design(z,knots),y,w).tolist() if best!='previous' else [0,old['slope']]
    config=dict(estimator_sha256=old['estimator_sha256'],method=best,knots=knots,params=params,development=records)
    print(json.dumps(config,indent=2))
    (path.parent/'candidate.json').write_text(json.dumps(config,indent=2))

if __name__=='__main__':
    with threadpool_limits(limits=1):run(Path(sys.argv[1]))
