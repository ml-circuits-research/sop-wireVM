"""Paired descriptive intervals conditional on frozen alternative contexts and fitted checkpoints."""
from panel import work,root,soda
import numpy as np
import json

def run():
    tags=['point-mix-2000','point-mix-9492','point12-mix-9492','pointbind-mix-9492',
          'wire-mix-2000','wire-mix-9492','e18','pointwarm-3670','pointattention-3670']
    credit={}
    ids=None
    for tag in tags:
        with np.load(work/(tag+'-costs.npz')) as data:
            if ids is None:ids=data['indices']
            assert np.array_equal(ids,data['indices'])
            values=data['losses'][ids>=1024,:4]
            risk=values[:,:,0]/values[:,:,1]
            best=risk==risk.min(1,keepdims=True)
            credit[tag]=best[:,0]/best.sum(1)
            assert abs(credit[tag].mean()-json.loads((root/(tag+'-likelihood.json')).read_text())['four_way_top1'])<1e-6
    labels=[s for s,_,_ in soda()]
    shard=np.array([labels[i] for i in ids if i>=1024])
    groups=np.unique(shard)
    weights=(groups[:,None]==shard[None,:]).astype(float)
    indices=np.random.default_rng(307).integers(len(groups),size=(5000,len(groups)))
    sizes=weights.sum(1)[indices].sum(1)
    def interval(x):
        vals=(weights@x)[indices].sum(1)/sizes
        return [float(x.mean()),*np.quantile(vals,[.025,.975]).tolist()]
    result=dict(n=len(shard),shards=len(groups),rates={k:interval(v) for k,v in credit.items()})
    pairs=[(1,0),(2,1),(3,1),(5,4),(5,1),(6,5),(8,7)]
    result['delta']={tags[i]+' minus '+tags[j]:interval(credit[tags[i]]-credit[tags[j]]) for i,j in pairs}
    (root/'intervals.json').write_text(json.dumps(result,indent=2)+'\n')
    for k,v in result['delta'].items():print(k,[round(100*t,2) for t in v])
if __name__=='__main__':run()
