"""Construct a role by candidate projection from observations, joining targets only in training."""
from collections import defaultdict
import json
import numpy as np

from binder import side
from candidates import extend
from evidence import PLAN, HERE, OUT, load, sha, source
from freeze_addresses import parent
from prefixes import read, timeline
from reviews import setup
from wirevm.tools import discourse as m, trajectory as t, obligations as o, revisable_state as rs


def observations(split, *, hide=False):
    train = split=='train'
    schema,ds = source(split)
    kits,_,ref,_ = setup(schema,split,ds,extend)
    syntax,meta = read(ds)
    assert meta['digest']==ref['digest'] and meta['reader']==ref['reader']
    methods = {c.name:c for c in m.contracts(schema)}
    locked = {} if train else parent(split)
    seen = set(t.coordinates(source('train')[0])) if not train else set()
    inputs = load(HERE/'sources.json')
    raw = (OUT/(split+'-sources.json')).read_bytes()
    assert inputs['protocol']==PLAN and inputs['splits'][split]['sha256']==sha(raw)
    questions = defaultdict(dict)
    for n,i,k,null,spans in json.loads(raw):
        questions[n,i][k] = null,spans
    del raw

    def finish(tasks, scorer):
        rows = [v for *_,bindings in tasks for _,v in bindings]
        scores = scorer(rows)
        offset = 0
        for key,state,c,teacher,bindings in tasks:
            subset = scores[offset:offset+len(bindings)]
            offset += len(bindings)
            review = o.inspect(state,c,[0.,0.,1.],subset)
            inherited = {k:link.value for k,link in review.identified.items()}
            if not train:
                p = locked.pop(key)
                if not hide:
                    assert inherited==p['values'] and list(review.holes)==p['holes']
            grid = rs.project(state,c,inherited,bindings,subset,questions.pop(key,{}))
            yield key,c,grid,inherited,teacher,int(c.service not in seen)
        assert offset==len(scores)

    batch = {k:[] for k in kits}
    for n,turns in ds:
        f = side(n) if train else 0
        vocab,scorer,codec = kits[f]
        events = []
        for i,(before,call),u,_ in timeline(turns):
            if i:
                if hide and call:
                    call = (call[0],{},[])
                events.append(t.event(i-1,before,syntax[before],vocab,'SYSTEM',call,codec))
            events.append(t.event(i,u,syntax[u],vocab,'USER',codec=codec))
            if train:
                logged = turns[i+1][1]
                if not logged:
                    continue
                c = methods[logged[0]]
                target = logged[1]
            else:
                if (n,i) not in locked:
                    continue
                c = methods[tuple(locked[n,i]['method'])]
                target = None
            for _,spans in questions.get((n,i),{}).values():
                for _,step,a,b,v in spans:
                    assert step<=i and syntax[turns[step][0]] and turns[step][0][a:b]==v
            state = m.Position(events,t.vocabulary())
            batch[f].append(((n,i),state,c,target,list(state.bindings(c))))
        if len(batch[f])>=512:
            yield from finish(batch[f],scorer)
            batch[f].clear()
    for f,items in batch.items():
        yield from finish(items,kits[f][1])
    assert not locked and not questions


def train_data(*, hide=False, out=OUT, here=HERE, protocol=PLAN):
    features,roles,calls,targets = [],[],[],[]
    available, supplied, complete = 0,0,0
    for _,c,grid,_,label,_ in observations('train',hide=hide):
        success = True
        calls.append(len(grid))
        for k,cells in grid.items():
            roles.append(len(cells))
            features.extend(a.features for a in cells)
            index = next((j for j,a in enumerate(cells) if a.value==label.get(k)),0)
            targets.append(index)
            if k in label:
                supplied += 1
                available += int(index>0)
                success &= index>0
        complete += int(success)
        if len(calls)%10000==0:
            print('operations',len(calls),flush=True)
    assert len(calls)==50623
    x = np.asarray(features,np.float32)
    path = out/'training.npz'
    np.savez_compressed(path,x=x,roles=roles,calls=calls,y=targets)
    info = dict(protocol=protocol,operations=len(calls),roles=len(roles),max_fields=max(calls),
                max_values=max(roles),rows=len(x),features=x.shape[1],supplied=supplied,
                supported=available,complete=complete,sha256=sha(path.read_bytes()))
    print(info,flush=True)
    (here/'training.json').write_text(json.dumps(info,indent=2)+'\n')


if __name__=='__main__':
    train_data()
