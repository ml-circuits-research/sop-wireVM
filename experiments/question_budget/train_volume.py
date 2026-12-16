"""Hold exposure counts and the public upstream observers fixed across training pools."""
import json
import numpy as np
import torch
from train_budget import HERE,STORE,SEEDS,QuestionScorer,q,original,load as load_passes
from training_targets import NAME,HEAD
from score_changes import rows_from

PLAN=q.sha((HERE/'volume.md').read_bytes())
SIZES=(25,50,100)


def training_ids():
    rows=rows_from(NAME,q.load(original.HERE/'targets.json')['manifest'],HEAD)
    ids=sorted({v['dialogue'] for v in rows if not v['social']},
               key=lambda s:q.sha(('question-budget/'+s).encode()))
    assert len(ids)==16142
    rank={uid:i for i,uid in enumerate(ids)}
    return np.array([rank[v['dialogue']] if not v['social'] else -1 for v in rows]),len(ids)


def expand(available,targets):
    rng=np.random.default_rng(731)
    indices=np.arange(len(targets))
    for mask in (targets>0,targets==0):
        dest=np.flatnonzero((available>=0)&mask)
        take=dest[available[dest]==1]
        assert len(take)
        indices[dest]=np.resize(rng.permutation(take),len(dest))
    assert np.array_equal(targets>0,targets[indices]>0)
    assert np.array_equal(np.unique(indices),np.flatnonzero(available!=0))
    return indices


def load():
    meta=q.load(HERE/'volume-fit.json')
    assert meta['plan']==PLAN and meta['parent']==q.sha((HERE/'fit.json').read_bytes())
    nets={100:load_passes()[12]}
    for size in SIZES[:-1]:
        nets[size]=[]
        for seed in SEEDS:
            item=meta['sets'][str(size)]['seeds'][str(seed)]
            path=STORE/str(size)/item['file']
            assert q.sha(path.read_bytes())==item['sha256']
            nets[size].append(QuestionScorer.load(path))
    return nets


if __name__=='__main__':
    torch.set_num_threads(1)
    path=original.STORE/'inputs.npz'
    assert q.sha(path.read_bytes())==q.load(HERE/'fit.json')['inputs']
    ranks,total=training_ids()
    with np.load(path,allow_pickle=False) as z:
        point,x,y,b,lengths=[z[k] for k in ('points','features','targets','belongs','lengths')]
    offsets=np.cumsum(lengths)-lengths
    report=dict(plan=PLAN,parent=q.sha((HERE/'fit.json').read_bytes()),sets={})
    for size in SIZES[:-1]:
        chosen=total*size//100
        available=np.where(ranks<0,-1,(ranks<chosen).astype(int))
        idx=expand(available,y)
        n=lengths[idx]
        start=offsets[idx]-(np.cumsum(n)-n)
        flat=np.repeat(start,n)+np.arange(n.sum())
        data=(*(torch.as_tensor(a,device='cuda') for a in (point[idx],x[flat],y[idx],b[flat].astype(bool))),n)
        out=STORE/str(size)
        out.mkdir(exist_ok=True)
        result=dict(dialogues=chosen,requests=int(((available==1)&(y>0)).sum()),
                    unique=int((available!=0).sum()),indices=q.sha(idx.tobytes()),seeds={})
        for seed in SEEDS:
            fit=original.fit(data,'coordinates',seed,output=out)
            ref=q.load(original.HERE/'fit.json')['coordinates'][str(seed)]
            assert fit['initial']==ref['initial'] and fit['steps']==ref['steps']==2340
            result['seeds'][seed]=fit
        report['sets'][size]=result
        del data
    (HERE/'volume-fit.json').write_text(json.dumps(report,indent=2)+'\n')
    load()
