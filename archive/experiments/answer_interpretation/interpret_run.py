"""Run the two new conditions. The original policy trajectories are already sealed."""
from multiprocessing import get_context
import json

import torch

from learn_meaning import c,q,model,HERE,STORE,PLAN,FIT,Interpreted
from repeat_live import binary,BOOK,SEEDS,all_models
from simulate import env,SPLITS
import simulate as sim

ARM=('typed','combined')
FROZEN=HERE/'sealed.json'


def live(uid):
    outputs=[]
    for view in views:
        c.views[0]=view
        outputs.append(sim.live(uid))
    return outputs


if __name__=='__main__':
    torch.set_num_threads(1)
    sim.models=all_models()[::2]
    table,ranker=model()
    book=q.load(BOOK)
    result=dict(design=PLAN,parent=q.sha(BOOK.read_bytes()),fit=q.sha(FIT.read_bytes()),seeds=SEEDS)
    for split in SPLITS:
        env.setup(split)
        views=[Interpreted(c.views[0],table,ranker,learned) for learned in (False,True)]
        with get_context('fork').Pool(14) as pool:
            paired=pool.map(live,c.p.ds,chunksize=6)
        base=q.load(env.STORE/('repeated-'+split+'.json'))
        assert q.sha(binary(base))==book[split]['sha256']
        result[split]={}
        for arm,paths in zip(ARM,zip(*paired),strict=True):
            for (w,now),(n,old) in zip(paths,base,strict=True):
                assert w==n
                for j,t in enumerate(now):
                    assert t[0]==old[4*(j//2)+j%2][0]
            raw=binary(paths)
            (STORE/(arm+'-'+split+'.json')).write_bytes(raw)
            result[split][arm]=dict(episodes=len(paths),sha256=q.sha(raw))
            print(split,arm,result[split][arm],flush=True)
    FROZEN.write_text(json.dumps(result,indent=2)+'\n')
