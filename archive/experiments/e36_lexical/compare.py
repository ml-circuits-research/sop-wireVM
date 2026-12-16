"""Paired comparisons across sessions with the same prompts, reply targets and update budget."""
import hashlib
import json
import sys

import numpy as np
from prior import root, work
from panel import norm
import quality


def paired(x,y):
    assert x.shape==y.shape
    idx = np.random.default_rng(361).integers(len(x),size=(3000,len(x)))
    def ratio(p):
        s=p[idx].sum(1)
        return s[:,0]/s[:,1]
    result = dict(fixed_hits=float(x[:,0].sum()),learned_hits=float(y[:,0].sum()),denominator=int(x[:,1].sum()))
    assert np.array_equal(x[:,1],y[:,1])
    result.update(delta=float((y[:,0]-x[:,0]).sum()/x[:,1].sum()),
                  ci=np.quantile(ratio(y)-ratio(x),[.025,.975]).tolist())
    return result


def details(tag):
    rows,df,n=quality.prepare()
    out=json.loads((work/(tag+'-free.json')).read_text())[:512]
    data=[]
    def specific(text):
        return {w for w in norm(text).split() if df[w]/n<.01}
    for (_,key,turns),(d,uid,answers) in zip(rows[1024:1536],out,strict=True):
        assert d=='soda' and key==uid
        prior=set()
        eligible=hits=0
        for i,(u,r) in enumerate(zip(turns[::2],answers,strict=True)):
            now=specific(u['text'])
            if i and now-prior:
                eligible+=1
                hits+=int(bool(specific(r['text']) & (now-prior)))
            prior.update(now)
        data.append((hits,eligible))
    hits,n=np.sum(data,axis=0)
    metrics=json.loads((root/(tag+'-quality.json')).read_text())['soda']['metrics']
    assert n==896 and abs(hits/n-metrics['new_detail'])<.00001
    return np.array(data)


def run(stage):
    progress=json.loads((work/'progress.json').read_text())
    stages=progress['stages'][:stage]
    assert len(stages)==stage
    tags=[f'{name}-{stage:02d}' for name in ('fixed','learned')]
    result=dict(steps=sum(r['steps'] for r in stages),stage=stage,
                training_items=sum(s['items'] for r in stages for s in r['sources'].values()),
                training_wires=sum(s['wires'] for r in stages for s in r['sources'].values()),
                target_wires=sum(s['targets'] for s in stages),unknown_labels=sum(s['unknown'] for s in stages),
                sha256={k:hashlib.sha256((work/k/'assistant.zip').read_bytes()).hexdigest() for k in tags},
                new_detail=paired(*[details(k) for k in tags]))
    scores=[np.load(work/(tag+'-prior.npz')) for tag in tags]
    for key in ('fixed','legacy'):
        assert np.array_equal(scores[0][key],scores[1][key])
    for key,mask in [('e26',scores[0]['legacy']),('all',slice(None)),('no_copy',scores[0]['fixed'])]:
        values=[s['credit'][mask] for s in scores]
        result[key]=paired(*[np.stack([v,np.ones(len(v))],axis=1) for v in values])
    print(result,flush=True)
    (root/f'paired-{stage:02d}.json').write_text(json.dumps(result,indent=2)+'\n')
    (root/f'training-{stage:02d}.json').write_text(json.dumps(dict(settings=progress['settings'],stages=stages),indent=2)+'\n')


if __name__=='__main__':
    run(int(sys.argv[1]))
