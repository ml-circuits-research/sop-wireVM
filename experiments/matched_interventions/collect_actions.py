"""Build each public choice set through the first unsupported step on the demonstrated path."""
import json
import argparse
from multiprocessing import get_context
from time import perf_counter
from collections import Counter

import numpy as np
import torch

import pack_transitions as p
from hidden import q
from archive import episodes,match,MAX_FIELDS,HERE,STORE,PLAN
from wirevm.tools.intervention import Interventions,Kind


def init(split):
    global records,views,training,unseen
    training = split=='train'
    p.init(split)
    schema = q.source(split if split!='soda' else 'test')[0]
    records = {} if split=='soda' else episodes(split,schema)
    if split!='soda':
        assert set(p.ds)==set(records)
    policies = p.parent.policies if training else [q.policy]
    views = [Interventions(schema,policy,MAX_FIELDS) for policy in policies]
    known = {s['service_name'] for s in q.source('train')[0]}
    unseen = {s['service_name'] for s in schema}-known


def position(uid,messages,actions):
    return views[p.side(uid) if training else 0].observe(messages,actions)


def sample(uid):
    turns = p.ds[uid]
    steps = records.get(uid,())
    if steps:
        call = turns[2*len(steps)-1][1]
        assert call and all(not o for _,o in turns[:2*len(steps)-1])
        novel = int(call[0][0] in unseen)
    else:
        novel = 0
    messages,actions,mats,labels = [],[],[],[]
    for j in range(max(1,len(steps))):
        text = turns[2*j][0]
        messages.append((text,p.syntax[text]))
        obs = position(uid,messages,actions)
        mats.append(obs.features)
        step = steps[j] if steps else None
        k = match(obs.choices,step) if steps else 0
        labels.append([len(obs.choices),k,int(step.kind) if step else 0,
                       int(step.examples) if step else 0,int(bool(step and step.action)),
                       [int(a.kind)+4*int(a.transactional) for a in obs.choices]])
        if not k:
            break
        actions.append(obs.choices[k])
    return uid,len(steps),novel,labels,obs.memory,np.concatenate(mats)


def build(split):
    start = perf_counter()
    init(split)
    positions,buf = [],[]
    counts = Counter()
    nsteps = Counter()
    mem = None
    with get_context('fork').Pool(14) as pool:
        for i,(uid,depth,new,labels,memory,features) in enumerate(pool.imap(sample,p.ds,chunksize=10)):
            if mem is None:
                mem = memory
            assert mem==memory and np.isfinite(features).all()
            key = str(i) if split=='soda' else uid
            positions.append([key,depth,new,labels])
            buf.append(features)
            nsteps[min(depth,3)] += 1
            _,target,kind,hints,formed,_ = labels[-1]
            if target:
                assert kind==Kind.OPERATION and len(labels)==depth
                counts['possible'] += 1
                counts['multiple'] += int(depth>=3)
                counts['intervention'] += int(depth>1)
            elif hints:
                counts['examples'] += 1
            elif kind:
                counts[Kind(kind).name.lower()+('_not_offered' if formed else '_unrepresented')] += 1
            else:
                counts['other'] += 1
            if (i+1)%2000==0:
                print(split,i+1,round(perf_counter()-start,1),flush=True)
    data = np.concatenate(buf)
    x,y = STORE/(split+'.npy'),STORE/(split+'.json')
    np.save(x,data,allow_pickle=False)
    y.write_text(json.dumps(positions,separators=(',',':')))
    result = dict(protocol=PLAN,dialogues=len(positions),turns=sum(len(a[-1]) for a in positions),
                  shape=list(data.shape),memory=mem,depth={str(k):v for k,v in nsteps.items()},
                  counts=counts,sha256=q.sha(x.read_bytes()),steps=q.sha(y.read_bytes()))
    (HERE/(split+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(split,result,round(perf_counter()-start,1),flush=True)


def load(split):
    x,y = STORE/(split+'.npy'),STORE/(split+'.json')
    meta = q.load(HERE/(split+'.json'))
    assert meta['protocol']==PLAN and meta['sha256']==q.sha(x.read_bytes()) and meta['steps']==q.sha(y.read_bytes())
    return np.load(x,allow_pickle=False),q.load(y),meta['memory']


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('panels',nargs='+')
    torch.set_num_threads(1)
    for split in parser.parse_args().panels:
        build(split)
