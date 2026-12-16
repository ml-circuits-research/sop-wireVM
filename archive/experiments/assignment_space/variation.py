"""Post-score check of variation in conditional modes, marginal dependence and lost assignments."""
from collections import Counter
import itertools
import json
from multiprocessing import get_context

import numpy as np
import torch
from measure_space import q,HERE,jobs,observations
from fit_space import load_model
from wirevm.tools.joint_transition import bind
from wirevm.tools.assignment_space import project,best_assignment,marginal_choice


def kind(a,b):
    changed = {'add' if k not in a else 'drop' if k not in b else 'replace'
               for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
    return next(iter(changed)) if len(changed)==1 else 'mixed'


@torch.inference_mode()
def inspect(task):
    (n,menus,ids),(uid,rows) = task
    assert n==uid
    lookup = {(j,i):(a,b) for j,i,a,b,*_ in rows}
    turns = q.ds[n]
    prefix = []
    machine = q.policy.base.policy.dialogue.interpreter
    events = Counter()
    tv = []
    for t,(text,obs) in enumerate(turns):
        prefix.append((text,q.syntax[text],obs))
        if t%2 or ids[t//2][1]<2:
            continue
        idx = ids[t//2][1]
        method,base,_,tx,local = menus[t//2][2][idx-2]
        c = q.methods[tuple(method)]
        d,_ = bind(q.policy,prefix,machine.context(prefix),c,local)
        s = project(q.policy,prefix,d)
        weights,axes = model.distribution(s)
        parent = s.targets(base)
        distinct = [p for p in axes if len(p)>1]
        contingent = [p for p in distinct if np.unique(p.argmax(0)).size>1]
        events.update(observations=1,at_least_two_options=int(bool(distinct)),
                      at_least_two_roles=int(len(distinct)>=2),multiple_anchors=int(len(weights)>1),
                      mode_changes=int(bool(contingent)),two_mode_changes=int(len(contingent)>=2))
        # For each pair compare the exact two-role marginal with its independent product.
        def distance(p,r):
            joint = (p*weights)@r.T
            separate = np.outer(p@weights,r@weights)
            return .5*float(np.abs(joint-separate).sum())
        if len(distinct)>1:
            tv.append(max(distance(p,r) for p,r in itertools.combinations(distinct,2)))
        a = marginal_choice(weights,axes,parent)
        b,_ = best_assignment(weights,axes,parent)
        marginal,joint = s.select(a).values,s.select(b).values
        assert (marginal,joint)==lookup[t,idx]
        events['different'] += int(a!=b)
        target = turns[t+1][1]
        if not target or target[0]!=c.name:
            continue
        gold = target[1]
        if (base==gold)==(joint==gold):
            continue
        effect = 'lost' if base==gold else 'gained'
        events[effect] += 1
        events[effect+'_'+kind(base,joint)] += 1
        events[effect+'_transactional'] += int(tx)
        changed = {k for k in base.keys()|joint.keys() if base.get(k)!=joint.get(k)}
        events[effect+'_one_role'] += int(len(changed)==1)
        events[effect+'_touches_addition'] += int(bool(changed & d.extra.keys()))
        events[effect+'_default_only'] += int(all(q.policy.base.policy.dialogue.sources.defaults[c.name].get(k)
                                      in (base.get(k),joint.get(k)) and k in
                                      q.policy.base.policy.dialogue.sources.defaults[c.name] and
                                      (k not in base or k not in joint) for k in changed))
    return events,tv


if __name__=='__main__':
    torch.set_num_threads(1)
    model = load_model()
    report = {}
    for split in ('dev','test'):
        q.setup(split)
        counts = Counter()
        distances = []
        tasks = list(zip(jobs(split),observations(split),strict=True))
        with get_context('fork').Pool(8) as pool:
            for c,values in pool.imap(inspect,tasks,chunksize=10):
                counts.update(c)
                distances.extend(values)
        data = q.load(HERE/'results.json')[split]['scores']
        assert data['disagreements']==counts['different'] and counts['observations']==data['proposals']
        assert data['calls']['gained'][2]==counts['gained'] and data['calls']['lost'][2]==counts['lost']
        report[split] = dict(counts=counts,largest_pair_tv=dict(n=len(distances),mean=float(np.mean(distances)),
              median=float(np.median(distances)),p95=float(np.quantile(distances,.95)),maximum=max(distances)))
        print(split,report[split],flush=True)
    (HERE/'variation.json').write_text(json.dumps(report,indent=2)+'\n')
