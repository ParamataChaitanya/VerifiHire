"""Out-of-fold scores for probability calibration. Never reads test examples."""
import sys,csv,gc
from pathlib import Path
import numpy as np
from sklearn.base import clone
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
from validate_scores import read,ROOT
from phase_model import bundle,features

def run(out):
    csv.field_size_limit(1000000)
    word,(char,_),_,_,_=bundle()
    base=read('train')
    meta=read('validation')
    data=base+meta
    text=np.array([r['text'] for r in data],object)
    y=np.array([int(r['fraudulent']) for r in data])
    source=np.array([r['source'] for r in data])
    groups=np.array([r['group'] for r in data])
    assert set(groups[:len(base)]).isdisjoint(groups[len(base):])
    z=np.full(len(data),np.nan)
    fold=np.zeros(len(data),int)
    out.mkdir(exist_ok=True,parents=True)
    for i,(fit,hold) in enumerate(StratifiedGroupKFold(4,shuffle=True,random_state=172).split(text,y,groups)):
        fold[hold]=i
        assert set(groups[fit]).isdisjoint(groups[hold])
        print('Starting fold',i+1,len(hold),flush=True)
        a=fit[fit<len(base)]
        b=fit[fit>=len(base)]
        wm=clone(word)
        cv=clone(char)
        # Preserve the original word vocabulary policy and the extra benign sample weight.
        extra=source[a]=='synthetic_genuine'
        wm['tfidf'].fit(text[a[~extra]])
        X=wm['tfidf'].transform(text[a])
        weights=np.where(extra,2.,1.)
        for k in (0,1):
            mask=y[a]==k
            weights[mask]*=len(a)/(2*weights[mask].sum())
        wm['classifier'].fit(X,y[a],sample_weight=weights)
        cv.fit([s[:4000] for s in text[a]],y[a])
        index=(cv,[X[y[a]==k].T.tocsr() for k in (1,0)])
        scores=features(wm,index,text[np.r_[b,hold]])
        layer=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500))
        layer.fit(scores[:len(b)],y[b])
        z[hold]=layer.decision_function(scores[len(b):])
        print('Completed',i+1,flush=True)
        del wm,cv,X,index,scores
        gc.collect()
    assert np.isfinite(z).all()
    np.savez(out/'development.npz',z=z,y=y,fold=fold,groups=groups,source=source)

if __name__=='__main__':
    with threadpool_limits(limits=2):run(Path(sys.argv[1]))
