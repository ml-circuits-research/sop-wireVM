"""Train a comparison between the original binding and supported corrections."""
import argparse
from multiprocessing import get_context
import json

import numpy as np
import torch

from build_translations import c,load,q,STORE,HERE,PLAN,TABLES
from score_actions import publish,rows_from
from wirevm.tools.answer_interpretation import proposals,Interpreted
from wirevm.tools.reply_binding import ReplyBinder
from wirevm.tools.intervention import Kind

KEYS=('dialogue','fold','ordinal','turn','options','target','prior_correct','available','table_only')
TRAIN=HERE/'training.json'
FIT=HERE/'fit.json'
TAG='answer-interpretation-train'
MATRIX=STORE/'features.npy'
NET=STORE/'meaning.npz'


def collect(uid):
    steps=c.records[uid]
    if len(steps)<2 or any(s.kind!=Kind.REQUEST or not s.action or s.examples for s in steps[:-1]):
        return []
    act=steps[-1].action
    if not act or act.transactional:
        return []
    fold=c.p.side(uid)
    parent=c.views[fold]
    history=[(t,c.p.syntax[t]) for t,_ in c.p.ds[uid][:2*len(steps):2]]
    own=[s.action for s in steps[:-1]]
    opts=parent.project(history)
    d=next((x for x in opts.decisions if x.projection.contract.name==(act.service,act.method)),None)
    if d is None:
        return []
    contract=d.projection.contract
    labels=dict(act.arguments)
    result=[]
    for f in proposals(parent.policy,tables[fold],history,own,d):
        answer=labels.get(f.role)
        target=f.values.index(answer) if answer in f.values else 0
        ordinal=(contract.required+contract.optional).index(f.role)
        added=int(target>0 and all(o.channel=='table' for o in f.sources[target]))
        result.append(((uid,fold,ordinal,f.turn,len(f.values),target,int(answer==f.values[0]),
                       int(answer in f.values),added),f.features))
    return result


def summarize(rows):
    for r in rows:
        assert r['fold']==c.p.side(r['dialogue'])
        assert r['options']>=2 and 0<=r['target']<r['options']
        assert (r['target']>0)+r['prior_correct']==r['available'] and r['turn']>=1
    return dict(dialogues=len({r['dialogue'] for r in rows}),roles=len(rows),
                available=sum(r['available'] for r in rows),prior_correct=sum(r['prior_correct'] for r in rows),
                changes=sum(r['target']>0 for r in rows),learned_only=sum(r['table_only'] for r in rows),
                entries=sum(r['options'] for r in rows))


def build():
    global tables
    c.init('train')
    tables=[load(0),load(1)]
    rows,blocks=[],[]
    with get_context('fork').Pool(14) as pool:
        for seq in pool.imap(collect,c.p.ds,chunksize=12):
            for row,x in seq:
                rows.append(row)
                blocks.append(x)
    matrix=np.concatenate(blocks)
    assert np.isfinite(matrix).all()
    np.save(MATRIX,matrix,allow_pickle=False)
    summary=summarize([dict(zip(KEYS,row,strict=True)) for row in rows])
    report=dict(protocol=PLAN,tables=q.sha(TABLES.read_bytes()),digest=q.sha(MATRIX.read_bytes()),
                manifest=publish('toolVSS/'+TAG+'-v1',KEYS,rows),shape=list(matrix.shape),**summary)
    TRAIN.write_text(json.dumps(report,indent=2)+'\n')
    print(summary,flush=True)


def data():
    report=q.load(TRAIN)
    assert report['protocol']==PLAN and report['tables']==q.sha(TABLES.read_bytes())
    rows=rows_from(TAG,report['manifest'],KEYS)
    assert all(report[k]==v for k,v in summarize(rows).items())
    return rows


def fit():
    rows=data()
    assert q.sha(MATRIX.read_bytes())==q.load(TRAIN)['digest']
    device='cuda' if torch.cuda.is_available() else 'cpu'
    x=torch.from_numpy(np.load(MATRIX,allow_pickle=False)).to(device)
    sizes=torch.tensor([r['options'] for r in rows])
    offsets=sizes.cumsum(0)-sizes
    y=torch.tensor([r['target'] for r in rows],device=device)
    seed=731
    torch.manual_seed(seed)
    model=ReplyBinder(x.shape[1],x.shape[1]).to(device)
    model.prepare(x)
    optimizer=torch.optim.AdamW(model.parameters(),lr=.002)
    losses=[]
    for epoch in range(12):
        cost=0.
        for b in torch.randperm(len(rows)).split(256):
            col=torch.arange(int(sizes[b].max()))
            valid=col<sizes[b,None]
            idx=(offsets[b,None]+col).masked_fill(~valid,0)
            scores=model(x[idx.to(device)])
            loss=torch.nn.functional.cross_entropy(scores.masked_fill(~valid.to(device),-torch.inf),y[b.to(device)])
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            cost+=len(b)*float(loss.detach())
        losses.append(round(cost/len(rows),6))
    model.cpu().eval().save(NET)
    restored=ReplyBinder.load(NET)
    assert all(torch.equal(a,b) for a,b in zip(model.state_dict().values(),restored.state_dict().values(),strict=True))
    report=dict(design=PLAN,training=q.sha(TRAIN.read_bytes()),seed=seed,device=torch.cuda.get_device_name(0)
                if device=='cuda' else device,batch=256,passes=12,losses=losses,
                size=NET.stat().st_size,parameters=sum(p.numel() for p in model.parameters()),
                sha256=q.sha(NET.read_bytes()))
    FIT.write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


def model():
    fit=q.load(FIT)
    assert fit['design']==PLAN and fit['training']==q.sha(TRAIN.read_bytes()) and fit['sha256']==q.sha(NET.read_bytes())
    return load('full'),ReplyBinder.load(NET)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=['build','fit','verify'])
    torch.set_num_threads(1)
    action=cli.parse_args().action
    if action=='build':
        build()
    elif action=='fit':
        fit()
    else:
        print(summarize(data()))
