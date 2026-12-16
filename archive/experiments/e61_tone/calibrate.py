"""Estimate a complementary lexical signal from GoEmotions training counts and rated word valence."""
import csv,hashlib,io,json
from collections import defaultdict,Counter
from zipfile import ZipFile
import numpy as np
from emotions import comments,WORD
from estimate import observations,lexical_report
from prepare_tone import ROOT,WORK,inputs
from train import WORK as PRIOR
from fit import save

SIGNS=['positive','negative','other']


def counts():
    total=Counter()
    words=defaultdict(Counter)
    for _,text,label in comments('train'):
        sign=label if label in SIGNS else 'other'
        total[sign]+=1
        for token in set(WORD.findall(text.lower())):
            if token.isalpha() and len(token)>=3:
                words[token][sign]+=1
    return total,words


def fit():
    inputs()
    rated={}
    for line in (WORK/'vader_lexicon.txt').read_text().splitlines():
        token,mean,*_=line.split('\t')
        if token.isalpha() and len(token)>=3:
            rated[token.casefold()]=float(mean)
    total,counts_by_word=counts()
    keys=sorted(set(rated)|{w for w,c in counts_by_word.items() if sum(c.values())>=5})
    freq=np.array([[counts_by_word[w][s] for s in SIGNS] for w in keys])
    val=np.array([rated.get(w,0.) for w in keys])
    prior=np.array([total[k] for k in SIGNS])/total.total()
    go=np.log((freq+32*prior)/(freq.sum(axis=1,keepdims=True)+32)/prior)
    dev=observations('dev')
    best=None
    for weight in (0.,.25,.5,.75,1.,1.5,2.):
        raw=go[:,0]-go[:,1]+val*weight
        polar=(np.maximum(go[:,0],go[:,1])>go[:,2]) | (np.abs(val*weight)>0)
        for threshold in (.4,.7,1.,1.25,1.5,1.75,2.,2.5):
            use=np.flatnonzero((abs(raw)>=threshold)&polar)
            lut={keys[i]:(SIGNS[int(raw[i]<0)],abs(raw[i]),freq[i].tolist()) for i in use}
            report=lexical_report(dev,lut,0.)
            if best is None or report['macro_f1']>best['dev']['macro_f1']:
                selected=lut
                best=dict(weight=weight,threshold=threshold,words=len(lut),dev=report)
    best.update(test=lexical_report(observations('test'),selected,0.),configurations=56)
    words=sorted(selected)
    result=dict(tone_words=np.array(words),tone_counts=np.array([selected[k][2] for k in words],np.int32),
                tone_sign=np.array([selected[k][0] for k in words]),
                tone_rating=np.array([round(rated.get(w,0.)*10) for w in words],np.int8))
    print(best,flush=True)
    return best,result


def run():
    report,extra=fit()
    with ZipFile(PRIOR/'toolVSS-e60.zip') as z:
        with np.load(io.BytesIO(z.read('acts.npz')),allow_pickle=False) as base:
            policy=dict(base)
    policy.update(extra)
    with (ROOT/'tone.csv').open() as f:
        tags=[(k,line['class']) for line in csv.DictReader(f) for k in line['families'].split()]
    for label in ['b','c']:
        path=WORK/f'toolVSS-e61{label}.zip'
        if label=='c':
            policy['tone_families']=np.array(tags)
        save(policy,path)
        report[label]=dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (ROOT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run()
