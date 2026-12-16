"""Freeze alternative assignments before joining any held operation targets."""
import json
from multiprocessing import get_context

import torch
from collect import q,HERE,PLAN,STORE,PARENT
from fit_space import load_model
from transition_scores import sealed,SPLITS
from wirevm.tools.joint_transition import bind
from wirevm.tools.assignment_space import project,compare

PARENTS = ('serial','scores')
DECODERS = ('original','marginal','joint')


def jobs(split):
    menus,choices = sealed(split)
    offset = 0
    for n,steps in menus:
        yield n,steps,choices[offset:offset+len(steps)]
        offset += len(steps)
    assert offset==len(choices)


@torch.inference_mode()
def freeze(item):
    n,steps,choices = item
    turns = q.ds[n]
    prefix = []
    results = []
    machine = q.policy.base.policy.dialogue.interpreter
    for j,(text,obs) in enumerate(turns):
        if text is not None:
            prefix.append((text,q.syntax[text],obs))
        if j%2:
            continue
        ids = sorted({i for i in choices[j//2][:2] if i>=2})
        if not ids:
            continue
        context = machine.context(prefix)
        for i in ids:
            name,args,full,tx,local = steps[j//2][2][i-2]
            c = q.methods[tuple(name)]
            d,_ = bind(q.policy,prefix,context,c,local)
            assert d.complete and full and args==d.values and c.transactional==tx
            space = project(q.policy,prefix,d)
            a,b,nodes = compare(space,model)
            roles = {k:vs for k,vs in space.axes}
            for v in [a,b]:
                assert v.complete and v.projection.contract==c
                assert all(v.values.get(k) in vs for k,vs in space.axes)
            results.append([j,i,a.values,b.values,nodes,roles])
    return n,results


if __name__=='__main__':
    torch.set_num_threads(1)
    model = load_model()
    report = dict(protocol=PLAN,prior=q.sha((PARENT/'frozen.json').read_bytes()),
                  fit=q.sha((HERE/'fit.json').read_bytes()))
    for split in SPLITS:
        q.setup(split)
        items = list(jobs(split))
        with get_context('fork').Pool(15) as pool:
            rows = pool.map(freeze,items,chunksize=8)
        blob = json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
        (STORE/(split+'.json')).write_bytes(blob)
        report[split] = dict(sha256=q.sha(blob),dialogues=len(rows),operations=sum(len(x) for _,x in rows))
        print(split,report[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(report,indent=2)+'\n')
