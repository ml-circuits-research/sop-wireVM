"""Run both policies under identical intervention and assignment rules."""
import json
from multiprocessing import get_context
import torch

import simulate as sim
from interpret_run import model,Interpreted,binary,SPLITS,FROZEN
from learn_sets import actors,SEEDS,FIT
from targets import env,c,q,HERE,STORE,PLAN

SEAL=HERE/'sealed.json'


def separate(group):
    return [[(w,[v for j,v in enumerate(traces) if j%4//2==arm]) for w,traces in group] for arm in (0,1)]


if __name__=='__main__':
    torch.set_num_threads(1)
    sim.models=actors()
    table,ranker=model()
    parent=q.load(FROZEN)
    out=dict(design=PLAN,fit=q.sha(FIT.read_bytes()),parent=q.sha(FROZEN.read_bytes()),seeds=SEEDS)
    for split in SPLITS:
        env.setup(split)
        c.views[0]=Interpreted(c.views[0],table,ranker)
        with get_context('fork').Pool(14) as pool:
            records=pool.map(sim.live,c.p.ds,chunksize=6)
        base,new=separate(records)
        assert q.sha(binary(base))==parent[split]['combined']['sha256']
        raw=binary(new)
        (STORE/(split+'.json')).write_bytes(raw)
        out[split]=dict(sha256=q.sha(raw),episodes=len(records))
        print(split,out[split],flush=True)
    SEAL.write_text(json.dumps(out,indent=2)+'\n')
