"""Train a field selector from system drafts and calls, without user annotations."""
import argparse
from collections import Counter
import json
from multiprocessing import get_context

import numpy as np
import torch

import collect_actions as c
from archive import Kind, STORE, HERE
from score_actions import q, publish, rows_from
from wirevm.tools.reply_binding import candidate_rows, ReplyBinder
from wirevm.tools.joint_transition import transitions

DESIGN = q.sha((HERE/'reply_binding.md').read_bytes())
KEYS = ('dialogue','turn','draft','ordinal','width','target')
NAMES = ('blind','addressed')
BLOB = STORE/'reply-features.npy'
FILE = HERE/'reply-training.json'
TAG = 'reply-binding-train'


@torch.inference_mode()
def collect(uid):
    messages,actions,prefix = [],[],[]
    rows,features = [],[]
    boundary = None
    policy = c.p.parent.policies[c.p.side(uid)]
    for j,step in enumerate(c.records[uid]):
        a = step.action
        if step.examples or a is None:
            break
        text = c.p.ds[uid][2*j][0]
        sop = c.p.syntax[text]
        messages.append((text,sop))
        prefix.append((text,sop,None))
        if a.kind in (Kind.OPERATION,Kind.CONFIRM) and any(
                b.kind==Kind.REQUEST and b.service==a.service for b in actions):
            opts = transitions(policy,prefix)
            decision = next((d for d in opts.decisions if d.projection.contract.name==(a.service,a.method)),None)
            if decision:
                target = dict(a.arguments)
                for i,axis in enumerate(candidate_rows(policy,messages,actions,decision)):
                    v = target.get(axis.role)
                    y = axis.values.index(v) if v in axis.values else -1
                    rows.append((uid,2*j,int(a.kind==Kind.CONFIRM),i,len(axis.values),y))
                    features.append(axis.features)
                    assert boundary in (None,axis.boundary)
                    boundary = axis.boundary
        prefix.append(('',None,None))
        actions.append(a)
    return rows,boundary,np.concatenate(features) if features else None


def build():
    c.init('train')
    rows,features,starts = [],[],set()
    with get_context('fork').Pool(14) as pool:
        for i,(items,boundary,x) in enumerate(pool.imap(collect,c.p.ds,chunksize=10),1):
            if items:
                rows.extend(items)
                starts.add(boundary)
                features.append(x)
            if i%3000==0:
                print(i,len(rows),flush=True)
    boundary, = starts
    x = np.concatenate(features)
    assert np.isfinite(x).all() and sum(r[-2] for r in rows)==len(x)
    np.save(BLOB,x,allow_pickle=False)
    digest = publish('toolVSS/'+TAG+'-v1',KEYS,rows)
    details = dict(design=DESIGN,boundary=boundary,features=q.sha(BLOB.read_bytes()),
                   shape=list(x.shape),manifest=digest)
    details.update(statistics(details))
    FILE.write_text(json.dumps(details,indent=2)+'\n')
    print(details,flush=True)


def statistics(details):
    rows = rows_from(TAG,details['manifest'],KEYS)
    assert details['design']==DESIGN and sum(r['width'] for r in rows)==details['shape'][0]
    assert all(-1<=r['target']<r['width'] and r['turn']>=2 for r in rows)
    return dict(dialogues=len(set(r['dialogue'] for r in rows)),
                positions=len({(r['dialogue'],r['turn']) for r in rows}),
                fields=len(rows),unknown=sum(r['target']<0 for r in rows),
                omitted=sum(r['target']==0 for r in rows))


def fit():
    meta = q.load(FILE)
    assert q.sha(BLOB.read_bytes())==meta['features'] and meta['design']==DESIGN
    rows = rows_from(TAG,meta['manifest'],KEYS)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    x = torch.from_numpy(np.load(BLOB,allow_pickle=False)).to(device)
    sizes = torch.tensor([r['width'] for r in rows])
    offsets = sizes.cumsum(0)-sizes
    y = torch.tensor([r['target'] for r in rows])
    ids = torch.where(y>=0)[0]
    report = dict(design=DESIGN,inputs=q.sha(FILE.read_bytes()),seed=731,passes=12,batch=256,
                  device=torch.cuda.get_device_name(0) if device=='cuda' else device)
    for name in NAMES:
        torch.manual_seed(report['seed'])
        model = ReplyBinder(x.shape[1],meta['boundary']).to(device)
        model.prepare(x)
        optimizer = torch.optim.AdamW(model.parameters(),lr=.002)
        losses = []
        for epoch in range(report['passes']):
            total = 0.
            for b in ids[torch.randperm(len(ids))].split(report['batch']):
                ix = torch.arange(int(sizes[b].max()))
                mask = ix<sizes[b,None]
                indices = (offsets[b,None]+ix).masked_fill(~mask,0)
                predicted = model(x[indices.to(device)],blind=name=='blind')
                loss = torch.nn.functional.cross_entropy(predicted.masked_fill(~mask.to(device),-torch.inf),y[b].to(device))
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
                total += float(loss.detach())*len(b)
            losses.append(round(total/len(ids),6))
            print(name,epoch+1,losses[-1],flush=True)
        path = STORE/('reply-'+name+'.npz')
        model.cpu().eval().save(path)
        check = ReplyBinder.load(path)
        assert all(torch.equal(v,check.state_dict()[k]) for k,v in model.state_dict().items())
        report[name] = dict(losses=losses,parameters=sum(p.numel() for p in model.parameters()),
                            size=path.stat().st_size,sha256=q.sha(path.read_bytes()))
    (HERE/'reply-fit.json').write_text(json.dumps(report,indent=2)+'\n')


def models():
    book = q.load(HERE/'reply-fit.json')
    assert book['design']==DESIGN and book['inputs']==q.sha(FILE.read_bytes())
    for name in NAMES:
        path = STORE/('reply-'+name+'.npz')
        assert book[name]['sha256']==q.sha(path.read_bytes())
        yield ReplyBinder.load(path)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('action',choices=['collect','fit','verify'])
    action = cli.parse_args().action
    torch.set_num_threads(1)
    if action=='collect':
        build()
    elif action=='fit':
        fit()
    else:
        meta = q.load(FILE)
        stats = statistics(meta)
        assert all(meta[k]==v for k,v in stats.items())
        print(stats)
