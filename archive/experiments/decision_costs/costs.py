"""Compute a fixed set of acceptance floors on four historical policies only."""
import argparse
from itertools import groupby
import json
import numpy as np
import torch

from original import HERE,STORE,DESIGN,CUTS,pack,q
from score_changes import load_sealed,rows_from,publish,HEADER as FULL
from freeze_changes import load,archive,PARENT,ORDER,GROUPS,SEEDS,decide

PREV=HERE.parent/'operation_changes'
MODES=('retained','combined','priced','unrestricted')
SECTIONS=([0],[1],[2,3,4],[5,6,7])
ORDERED=MODES[:2]+tuple(f'{m}_{s}' for m in MODES[2:] for s in SEEDS)
HEADER=('dialogue','calls')+tuple(f'{m}_{int(100*c)}' for m in ORDERED for c in CUTS)


@torch.inference_mode()
def probabilities(split):
    """Recompute likelihoods only from the frozen hidden features and completeness flags."""
    records,path=archive(split,'hidden',q.load(PARENT/'frozen.json')[split]['hidden'])
    with np.load(path,allow_pickle=False) as z:
        raw,offsets=z['features'],z['steps']
    ids=[0,*GROUPS[2]]
    ready=[]
    choices=[]
    for (uid,steps),(other,series) in zip(records,load_sealed(q.load(PREV/'frozen.json'),split,'hidden'),strict=True):
        assert uid==other and len(steps)==len(series)
        for menu,actions,_ in series:
            ready.extend([[args[i] is not None for i in ids] for _,_,_,args in menu])
            choices.append([actions[i] for i in ids])
    ready=np.asarray(ready)
    assert np.array_equal(raw[:,0],ready[:,0])
    lengths=np.diff(offsets)
    x=torch.from_numpy(raw)
    assigned=torch.from_numpy(ready)
    expected=torch.as_tensor(choices)
    probs=torch.zeros((len(lengths),len(ids)))
    for width in np.unique(lengths):
        rows=torch.from_numpy(np.flatnonzero(lengths==width))
        for part in rows.split(512):
            ix=torch.from_numpy(offsets)[part,None]+torch.arange(int(width))
            batch=x[ix][:,None].repeat(1,len(ids),1,1)
            batch[:,:,:,0]=assigned[ix].transpose(1,2)
            batch=batch.flatten(0,1)
            score=scorer(batch,torch.ones(batch.shape[:2],dtype=torch.bool))
            actual=decide(score,batch[:,:,4].bool())
            assert torch.equal(actual,expected[part].flatten(0,1))
            best=score.softmax(1).gather(1,actual[:,:1])
            probs[part]=best.view(len(part),len(ids))
    return probs.numpy(),[uid for uid,_ in records]


def build(split):
    historical=q.load(HERE/'original.json')
    assert historical['protocol']==DESIGN
    file=STORE/f'{split}.json'
    assert q.sha(file.read_bytes())==historical[split]
    base=q.load(file)
    score,keys=probabilities(split)
    inputs=q.load(PREV/'results.json')[split]
    data=rows_from('operation-changes-'+split,inputs['manifest'],FULL)
    different=[ORDER[i]+'_hidden' for i in GROUPS[2]]
    t=0
    for i,((uid,arms),key,(name,rows)) in enumerate(zip(base,keys,groupby(data,lambda r:r['dialogue']),strict=True)):
        assert uid==key and name==(str(i) if split=='soda' else uid)
        records=list(rows)
        due=np.array([r['due'] for r in records],bool)
        probs=score[t:t+len(records)]
        t+=len(records)
        columns=np.array([[r['previous_hidden'],*[r[k] for k in different]] for r in records])
        raw=np.column_stack((columns[:,:1]%5,np.where(columns[:,1:]>=5,columns[:,1:]-5,0),columns[:,1:]%5))
        p=np.column_stack((probs,probs[:,1:]))
        codes=np.where(p[:,:,None]>=np.array(CUTS,dtype=p.dtype),raw[:,:,None],0)
        error=np.where(due[:,None,None],(codes!=2)&(codes!=4),codes!=0)
        category=np.where(codes==0,3,np.where(codes==1,1,2))
        first=np.take_along_axis(category,error.argmax(0)[None],axis=0)[0]
        outcomes=np.where(error.any(0),first,0)
        yield (name,int(due.sum()),*arms,*outcomes.ravel().tolist())
    assert t==len(score)


def measure(split,records):
    allrows=np.array([[r[k] for k in HEADER[1:]] for r in records])
    calls=allrows[:,0]
    x=allrows[:,1:].reshape(len(calls),len(ORDERED),len(CUTS))
    assert np.all((x>=0)&(x<=3))
    if split=='soda':
        assert not calls.any() and not (x==3).any()
        metrics=dict(social=x!=0)
    else:
        assert (calls>0).all()
        metrics=dict(complete=x==0,multiple=(x==0)&(calls[:,None,None]>1),wrong_read=x==1,wrong_tx=x==2)
    totals={k:v.sum(0) for k,v in metrics.items()}
    old=q.load(HERE.parent/'request_on_path/risk-results.json')[split]
    ref=q.load(PREV/'results.json')[split]
    expected={}
    if split=='soda':
        expected['social']=old['proposals']['totals'][:2]+[v for p in ('read','all')
                              for v in ref[p]['raw']['proposals'][4:7]]
    else:
        for metric,k in [('complete','hidden'),('multiple','hidden_multiple'),('wrong_read','wrong_reads'),('wrong_tx','hidden_tx')]:
            start=(old[k]['totals'][:2] if k!='wrong_reads' else
                   [a-b for a,b in zip(old['hidden_wrong']['totals'][:2],old['hidden_tx']['totals'][:2])])
            expected[metric]=start+[v for p in ('read','all') for v in ref[p]['raw'][k][4:7]]
    assert all(totals[k][:,-1].tolist()==expected[k] for k in totals)
    return {m:[{k:round(float(v[g,j].mean()),4) for k,v in totals.items()} for j in range(len(CUTS))]
            for m,g in zip(MODES,SECTIONS,strict=True)}


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args=cli.parse_args()
    torch.set_num_threads(2)
    out=HERE/'results.json'
    info=dict(protocol=DESIGN,cuts=list(CUTS),seeds=list(SEEDS))
    if not args.verify:
        scorer=load()[-1]
    for split in pack.SPLITS:
        tag='decision-costs-'+split
        if args.verify:
            digest=q.load(out)[split]['manifest']
        else:
            records=list(build(split))
            measure(split,[dict(zip(HEADER,r,strict=True)) for r in records])
            digest=publish('toolVSS/'+tag+'-v1',HEADER,records)
        values=rows_from(tag,digest,HEADER)
        info[split]=dict(manifest=digest,**measure(split,values))
        print(split,len(values),flush=True)
    if args.verify:
        assert info==q.load(out)
    else:
        out.write_text(json.dumps(info,indent=2)+'\n')
