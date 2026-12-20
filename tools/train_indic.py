"""Run from the project root. Only historical training rows and train families enter fitting."""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np,pandas as pd,joblib
from sklearn.pipeline import FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from threadpoolctl import threadpool_limits
from indic import ROOT,MODEL,TOKEN,normalize,detect,supported
from analyze import load_model

def metrics(y,pred):
    tn,fp,fn,tp=map(int,confusion_matrix(y,pred,labels=[0,1]).ravel())
    div=lambda a,b:round(a/b,5) if b else None
    return dict(n=len(y),matrix=[[tn,fp],[fn,tp]],accuracy=div(tp+tn,len(y)),precision=div(tp,tp+fp),
                recall=div(tp,tp+fn),f1=div(2*tp,2*tp+fp+fn),fpr=div(fp,fp+tn),fnr=div(fn,fn+tp))

def read():
    base=ROOT/'results/local'
    train,test=[pd.read_csv(base/(k+'.csv'),keep_default_na=False) for k in ('train','test')]
    assert set(train.group).isdisjoint(test.group)
    source=ROOT/'tools/indic_examples.tsv'
    families=pd.read_csv(source,sep='|',keep_default_na=False)
    assert not families.eq('').any().any()
    samples=families.reset_index().melt(id_vars=['index','split','fraud'],var_name='lang',value_name='text')
    samples=samples.rename(columns={'fraud':'fraudulent'})
    assert set(samples.fraudulent)=={0,1}
    for k,d in samples.groupby(['split','lang']):
        assert d.fraudulent.mean()==.5
    train=pd.concat([train,samples[samples.split=='train']],ignore_index=True)
    test['lang']='en'
    test=pd.concat([test,samples[samples.split=='test']],ignore_index=True)
    assert not train.text.eq('').any() and not train.text.duplicated().any()
    return train,test

def nearest(X,Y):
    return np.concatenate([(Y[i:i+64]@X.T).max(axis=1).toarray().ravel() for i in range(0,Y.shape[0],64)])

def run():
    tr,ev=read()
    old,_,_,cut=load_model()
    def legacy(text):
        rows=old['tfidf'].transform(text)
        # If no features match, runtime abstains. Count abstentions as no fraud alert.
        return (old['classifier'].predict_proba(rows)[:,1]>=cut)&(rows.getnnz(axis=1)>0)
    prev=legacy(ev.text)
    print('English baseline',metrics(ev.fraudulent[:3174],prev[:3174]),flush=True)
    train_text=tr.text.map(normalize)
    test_text=ev.text.map(normalize)
    # Fingerprint full historical texts without fitting to any test record.
    audit=TfidfVectorizer(ngram_range=(1,2),token_pattern=TOKEN,sublinear_tf=True,max_features=80000,dtype=np.float32)
    X=audit.fit_transform(train_text)
    dist=nearest(X,audit.transform(test_text))
    # Additional character similarity audit on the short translated families.
    short=ev.lang!='en'
    audit=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),dtype=np.float32)
    # Include unseen tokens in the duplicate detector only. Never feed this vocabulary to the classifier.
    synthetic=train_text[tr.lang.notna()]
    audit.fit(pd.concat([synthetic,test_text[short]]))
    A=audit.transform(synthetic)
    # Recalculate short-message word overlap without dropping unseen Indic vocabulary.
    words=TfidfVectorizer(ngram_range=(1,2),token_pattern=TOKEN,dtype=np.float32)
    words.fit(pd.concat([synthetic,test_text[short]]))
    dist[short]=np.maximum(nearest(words.transform(synthetic),words.transform(test_text[short])),nearest(A,audit.transform(test_text[short])))
    # Cross-script matches against the long historical pool use token sets, including unseen words.
    import re
    def terms(x):return set(re.findall(TOKEN,x))
    historical=[terms(x) for x in train_text[~tr.lang.notna()]]
    for i in ev.index[short]:
        tokens=terms(test_text[i])
        if any(len(tokens.intersection(h))>=.8*len(tokens.union(h)) for h in historical if len(h)*.8<=len(tokens)):
            dist[i]=1
    keep=(dist<.80)&~test_text.isin(set(train_text))&~test_text.duplicated()
    # Remove every translation if one member leaks.
    keep &= ~ev['index'].isin(ev.loc[short&~keep,'index'])
    print('Excluded',ev.loc[~keep].lang.value_counts().to_dict(),flush=True)
    result={'historical_rows':int(tr.lang.isna().sum()),'synthetic_rows':int(tr.lang.notna().sum()),
            'original_full_english':metrics(ev.fraudulent[~short],prev[~short]),'excluded':ev.loc[~keep].lang.value_counts().to_dict(),
            'train_sha256':hashlib.sha256((ROOT/'results/local/train.csv').read_bytes()).hexdigest(),
            'examples_sha256':hashlib.sha256((ROOT/'tools/indic_examples.tsv').read_bytes()).hexdigest()}
    del X,A
    # Bound character extraction on long English postings. Short examples retain all marks.
    if '--evaluate' in sys.argv:
        b=joblib.load(MODEL)
        feats,clf,names=b["features"],b["classifier"],b["names"]
    else:
        feats=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),token_pattern=TOKEN,sublinear_tf=True,max_features=55000,dtype=np.float32)),
                            ('char',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),sublinear_tf=True,max_features=85000,dtype=np.float32))])
        # Fit on historical content plus repeated short texts to retain rare Indic vocabulary.
        train_text=train_text.str[:1600]
        extra=tr.lang.notna()
        feats.fit(list(train_text)+list(train_text[extra])*12)
        X=feats.transform(train_text)
        w=np.ones(len(tr))
        for group in [extra,~extra]:
            for y in (0,1):
                mask=group&(tr.fraudulent==y)
                w[mask]=(750 if group is extra else 4500)/mask.sum()
        clf=LogisticRegression(C=4,max_iter=600,random_state=42)
        clf.fit(X,tr.fraudulent,sample_weight=w)
        names=feats.get_feature_names_out()
        print('Fitted',X.shape,flush=True)
    codes=ev.text.map(detect)
    use=codes.map(supported)
    candidates=clf.predict_proba(feats.transform(test_text.str[:1600]))[:,1]>=.5
    current=np.where(use,candidates,prev)
    result['updated_full_english']=metrics(ev.fraudulent[~short],current[~short])
    result['decision_changes_english']=int((prev[~short]!=current[~short]).sum())
    result['strata']={}
    for lang in ev.lang.unique():
        mask=keep&(ev.lang==lang)
        res={key:metrics(ev.fraudulent[mask],p[mask]) for key,p in [('old',prev),('new',current),('candidate',candidates)]}
        res['detected']=codes[mask].value_counts().to_dict()
        result['strata'][lang]=res
        print(lang,res['old']['matrix'],res['new']['matrix'],res['detected'],flush=True)
    if '--evaluate' not in sys.argv:
        MODEL.parent.mkdir(exist_ok=True)
        if MODEL.exists() and '--replace' not in sys.argv:raise SystemExit('Use --replace to archive and update only the multilingual model.')
        if MODEL.exists():
            import shutil
            shutil.copy2(MODEL,MODEL.with_suffix('.bak'))
        joblib.dump(dict(features=feats,classifier=clf,names=names),MODEL,compress=3)
    from analyze import analyze
    for lang in ev.lang.unique():
        if lang=="en":continue
        sub=ev[keep&(ev.lang==lang)]
        levels=[analyze(text,use_model=True)["risk_level"] for text in sub.text]
        result['strata'][lang]['review']=metrics(sub.fraudulent,[x in ("Medium","High") for x in levels])
        result['strata'][lang]['insufficient']=levels.count("Insufficient evidence")
    result['sha256']=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    (ROOT/'evidence/multilingual.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    with threadpool_limits(limits=2):run()
