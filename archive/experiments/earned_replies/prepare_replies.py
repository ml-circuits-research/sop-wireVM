"""Materialize public menus before consulting the demonstrated question targets."""
from collections import Counter
import csv
import gzip
import io
import json
from multiprocessing import get_context
import os
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
import collect_actions as actions
from trace_access import HERE,Kind,plain,q
from wirevm.sop import parse
from wirevm.tools.question_coordinates import public_requests,field_links

STORE=Path(os.environ['V'])
PLAN=q.sha((HERE/'protocol.md').read_bytes())


def openings():
    corpus=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'
    samples={}
    for i in range(3):
        folder=corpus/f'scale-soda-{i:04d}'
        meta=gzip.decompress((folder/'manifest.csv.gz').read_bytes())
        assert meta==(Path('dataset')/folder.name/'manifest.csv').read_bytes()
        with gzip.open(folder/'checksums.csv.gz','rt') as f:
            for chunk in csv.DictReader(f):
                raw=gzip.decompress((folder/(chunk['part']+'.gz')).read_bytes())
                assert q.sha(raw)==chunk['sha256']
                for row in csv.DictReader(io.StringIO(raw.decode())):
                    if row['turn']=='0' and row['split']=='train' and row['item'] not in samples and row['sop']:
                        assert row['text'] and parse(row['sop'])
                        samples[row['item']]=(row['text'],row['sop'])
    ordered=sorted(samples,key=lambda u:q.sha(u.encode()))
    return {uid:samples[uid] for uid in ordered[:16142]}


def example(uid):
    social=uid in controls
    p=actions.p
    view=actions.views[p.side(uid)]
    if social:
        events=[None]
    else:
        events=actions.records[uid]
    messages,history,rows=[],[],[]
    for j,event in enumerate(events):
        if social:
            text,sop=controls[uid]
        else:
            text=p.ds[uid][2*j][0]
            sop=p.syntax[text]
        messages.append((text,sop))
        obs=view.observe(messages,history)
        point=view.policy.base.policy.catalog.encode(sop)[0]
        keep=public_requests(obs)
        choices=[obs.choices[k] for k in keep]
        target=event.action if event and plain(event) and event.action in choices else None
        y=choices.index(target) if target else 0
        belongs=field_links(choices,target,actions.MAX_FIELDS)
        kind='social' if social else 'request' if y else event.kind.name
        rows.append((point,obs.features[keep],y,belongs,kind))
        if not y:
            break
        history.append(choices[y])
    return uid,rows


def prepare():
    global controls
    torch.set_num_threads(1)
    start=perf_counter()
    controls=openings()
    assert len(controls)==16142
    actions.init('train')
    assert not controls.keys()&actions.p.ds.keys()
    print('prepared',round(perf_counter()-start,2),flush=True)
    uids=list(actions.p.ds)+list(controls)
    keys,points,x,y,groups,lengths=[],[],[],[],[],[]
    counts=Counter()
    with get_context('fork').Pool(15) as pool:
        for n,(uid,batch) in enumerate(pool.imap(example,uids,chunksize=8),1):
            for j,(point,rows,label,link,kind) in enumerate(batch):
                keys.append((uid,j))
                points.append(point)
                x.append(rows)
                lengths.append(len(rows))
                y.append(label)
                groups.append(link)
                counts[kind]+=1
            if n%2000==0:
                print(n,len(keys),round(perf_counter()-start,2),flush=True)
    out=STORE/'inputs.npz'
    np.savez(out,points=np.stack(points),features=np.concatenate(x),lengths=lengths,
             targets=y,belongs=np.concatenate(groups))
    report=dict(protocol=PLAN,hash=q.sha(out.read_bytes()),positions=len(keys),
                ids=q.sha(json.dumps(keys).encode()),sgd=len(actions.p.ds),soda=len(controls),
                social=q.sha(json.dumps(controls).encode()),counts=counts,options=sum(lengths))
    (HERE/'training.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    prepare()
