"""Fit date-role direction without a service vocabulary or role-order convention."""
from collections import Counter,defaultdict
from multiprocessing import get_context
import json
import torch

from induce import Votes
from interventions import PLAN,original,inventory,install,init,trial
from hidden import HERE,q
from wirevm.tools.discourse import surface
from wirevm.tools.value_frames import kind
from wirevm.tools.entry_evidence import calendar_keys


def examples(split):
    schema,dialogs = q.source(split)
    desc = {(s['service_name'],f['name']):set(surface(f['description'])) for s in schema for f in s['slots']}
    for uid,turns in dialogs:
        for _,obs in turns:
            if not obs:
                continue
            s = obs[0][0]
            items = sorted((v,k) for k,v in obs[1].items() if kind(v)=='day')
            if len(items)==2 and items[0][0]!=items[1][0]:
                a,b = [k for v,k in items]
                yield uid,s,a,b,desc[s,a],desc[s,b]


def learn(data,omit=()):
    base = inventory(scopes={'closed','open'})
    votes = Votes(),Votes()
    for uid,_,a,b,x,y in data:
        if {a,b}==set(omit):
            continue
        left,right = set(surface(a.replace('_',' '))),set(surface(b.replace('_',' ')))
        for v,m,n in [(votes[0],left,right),(votes[1],x,y)]:
            v.add(uid,m-n,'lower')
            v.add(uid,n-m,'upper')
    labels = [v.learn() for v in votes]
    signs = defaultdict(set)
    for counter in labels:
        for w,(direction,*_) in counter.items():
            signs[w].add(direction)
    for direction in ('lower','upper'):
        base[direction] = sorted(k for k,d in signs.items() if d=={direction})
    return original(base),labels


def score(data,profile,pairs):
    install(profile)
    out = defaultdict(Counter)
    for _,service,a,b,*_ in data:
        pair = tuple(sorted((a,b)))
        order = calendar_keys(set(pair))
        flag = 'correct' if order==(a,b) else 'reversed' if order else 'abstain'
        out[service+'/'+'/'.join(pair)][flag] += 1
        out['familiar' if pair in pairs else 'unseen'][flag] += 1
    return out


if __name__=='__main__':
    torch.set_num_threads(1)
    data = list(examples('train'))
    pairs = sorted(set(tuple(sorted((a,b))) for _,_,a,b,*_ in data))
    profile,counts = learn(data)
    inverse = dict(profile)
    terms = profile['terms']
    inverse['terms'] = terms | dict(lower=terms['upper'],upper=terms['lower'])
    withheld = {}
    for pair in pairs:
        option,_ = learn(data,pair)
        subset = [r for r in data if set(r[2:4])==set(pair)]
        withheld['/'.join(pair)] = score(subset,option,set())['unseen']
    models = {'transferred':profile,'reversed':inverse}
    report = dict(protocol=PLAN,design=q.sha((HERE/'transfer.md').read_bytes()),profiles=models,
                  counts=counts,withheld=withheld,orders={s:score(examples(s),profile,pairs) for s in ('dev','test')})
    (HERE/'direction.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['orders'],withheld,flush=True)
    install(original(inventory()))
    results = dict(learned=q.sha((HERE/'direction.json').read_bytes()))
    for s in ('dev','test'):
        init(s)
        with get_context('fork').Pool(2) as pool:
            results[s] = dict(pool.map(trial,models.items()))
    (HERE/'direction-frozen.json').write_text(json.dumps(results,indent=2)+'\n')
