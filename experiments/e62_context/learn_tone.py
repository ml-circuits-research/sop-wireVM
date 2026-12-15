"""Fit term statistics on rVSS turns. Validation calibrates acceptable levels of opposing evidence."""
import csv,gzip,hashlib,io,json
from collections import Counter,defaultdict
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from read_comments import ROOT,WORK
from prepare_tone import WORK as RATINGS,inputs
from wirevm.tools import context_tone
from wirevm.corpus import multiline
from wirevm import parse
from fit import save
from experiments.e37_planning.export import publish

BASE=Path('models/toolVSS-e60.zip')
SIGNS=['positive','negative','other']


def examples(split):
    expected=json.loads((ROOT/'comments.json').read_text())[split]
    h=hashlib.sha256()
    with gzip.open(WORK/(split+'.csv.gz'),'rt') as f:
        for row in list(csv.reader(f))[1:]:
            h.update(json.dumps(row).encode())
            uid,sign,circuits=row
            yield sign,[parse(multiline(c)) for c in circuits.split(' || ')] if circuits else []
    if h.hexdigest()!=expected['sha256_rows']:
        raise ValueError('Reading cache mismatch')


def collect():
    inputs()
    ratings={}
    for line in (RATINGS/'vader_lexicon.txt').read_text().splitlines():
        t,value,*_=line.split('\t')
        if t.isalpha() and len(t)>=3:
            ratings[t.lower()]=float(value)
    total=Counter()
    by_term=defaultdict(Counter)
    for sign,sents in examples('train'):
        if not sents:
            continue
        total[sign]+=1
        for term in set().union(*(context_tone.words(s) for s in sents)):
            by_term[term][sign]+=1
    keys=sorted(set(ratings)|{w for w,c in by_term.items() if c.total()>=5})
    counts=np.array([[by_term[k][s] for s in SIGNS] for k in keys])
    count_header=['term','positive','negative','other']
    ledger=[['',*[total[s] for s in SIGNS]]]
    ledger.extend([k,*c.tolist()] for k,c in zip(keys,counts,strict=True) if c.sum())
    digest=publish('toolVSS/comment-counts-e62-v1',count_header,ledger)
    print('count ledger',digest,len(ledger),flush=True)
    prior=np.array([total[s] for s in SIGNS])/total.total()
    values=np.array([ratings.get(k,0.) for k in keys])
    return keys,counts,prior,values


def estimate(keys,counts,prior,values,alpha,weight):
    loglift=np.log((counts+alpha*prior)/(counts.sum(axis=1,keepdims=True)+alpha)/prior)
    scores=loglift[:,0]-loglift[:,1]+weight*values
    keep=(np.maximum(loglift[:,0],loglift[:,1])>=loglift[:,2])|(abs(weight*values)>0)
    return np.where(keep,scores,0.).astype(np.float32)


def calibrate():
    keys,counts,prior,values=collect()
    dev=[(label,context_tone.observations(sentences)) for label,sentences in examples('dev')]
    n=sum(s!='other' for s,_ in dev)
    best=None
    trace=[]
    for alpha in (4.,16.,32.,64.):
        for weight in (0.,.25,.5,.75,1.,1.5,2.):
            score=estimate(keys,counts,prior,values,alpha,weight)
            for threshold in np.arange(2,19)/4:
                used=np.flatnonzero(abs(score)>=threshold)
                table={keys[i]:float(score[i]) for i in used}
                hit=wrong=false=0
                for gold,observed in dev:
                    signal=context_tone.predict(observed,table)
                    if not signal:
                        continue
                    if gold=='other':
                        false+=1
                    elif gold==signal['sign']:
                        hit+=1
                    else:
                        wrong+=1
                trace.append([alpha,weight,threshold,hit,wrong,false,len(used)])
                if wrong>.02*n or false>.12*(len(dev)-n):
                    continue
                quality=(hit,-wrong,-false,-len(used))
                if best is None or quality>best:
                    best=quality
                    chosen=dict(alpha=alpha,weight=weight,threshold=threshold,hit=hit,wrong=wrong,
                                false_on_other=false,terms=len(used),polar=n,other=len(dev)-n)
                    data=dict(context_words=np.array([keys[i] for i in used]),context_strength=score[used],
                              context_counts=counts[used].astype(np.int32),context_rating=np.rint(values[used]*10).astype(np.int8))
    with (ROOT/'validation.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['prior','rating_weight','threshold','correct','opposite','polar_on_other','words'])
        w.writerows(trace)
    print('chosen',chosen,flush=True)
    return data,dict(selected=chosen,configurations=len(trace))


def run():
    extra,summary=calibrate()
    with ZipFile(BASE) as z:
        with np.load(io.BytesIO(z.read('acts.npz')),allow_pickle=False) as src:
            policy=dict(src)
    with (ROOT.parent/'e61_tone/tone.csv').open() as f:
        extra['tone_families']=np.array([(k,line['class']) for line in csv.DictReader(f) for k in line['families'].split()])
    np.savez_compressed(ROOT/'context.npz',**extra)
    out=WORK/'toolVSS-e62.zip'
    save(dict(policy,**extra),out)
    summary.update(sha256=hashlib.sha256(out.read_bytes()).hexdigest(),bytes=out.stat().st_size)
    (ROOT/'fit.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__=='__main__':
    run()
