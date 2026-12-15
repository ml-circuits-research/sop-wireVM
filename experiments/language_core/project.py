"""Materialize only the part of the frozen selector upstream of both lexical tables."""
import json
from multiprocessing import get_context
import torch
from hidden import q,STORE,selector,HERE,PARENT
from pack_transitions import arrays
from wirevm.tools.joint_transition import bind


@torch.inference_mode()
def positions(task):
    uid,steps = task
    machine = q.policy.base.policy.dialogue.interpreter
    prefix = []
    out = []
    for j,(text,obs) in enumerate(q.ds[uid]):
        prefix.append((text,q.syntax[text],obs))
        if j%2:
            continue
        grid = []
        ctx = machine.context(prefix)
        for name,args,complete,tx,local in steps[j//2][2]:
            d,_ = bind(q.policy,prefix,ctx,q.methods[tuple(name)],local)
            assert d.values==args and d.complete==complete
            grid.append(d.projection.values)
        out.append(grid)
    return uid,out


if __name__=='__main__':
    torch.set_num_threads(1)
    ref = {}
    for split in ('dev','test'):
        q.setup(split)
        _,data = arrays(split)
        with get_context('fork').Pool(14) as pool:
            r = pool.map(positions,data,chunksize=5)
        blob = json.dumps(r,sort_keys=True,separators=(',',':')).encode()
        (STORE/(split+'-base.json')).write_bytes(blob)
        ref[split] = dict(sha256=q.sha(blob),dialogs=len(r),prefixes=sum(len(v) for _,v in r))
        print(split,ref[split],flush=True)
    (HERE/'base.json').write_text(json.dumps(ref,indent=2)+'\n')
