"""Run the same five reference policies with just the public assignment view replaced."""
from multiprocessing import get_context
from pathlib import Path
import json
import os

import torch

import simulate as sim
from repeat_live import binary,BOOK,SEEDS,all_models
from simulate import c,env,q,SPLITS
from wirevm.tools.answer_frame import AnswerFrame

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['ADATA'])
PLAN=q.sha((HERE/'protocol.md').read_bytes())
SEALED=HERE/'sealed.json'


if __name__=='__main__':
    torch.set_num_threads(1)
    sim.models=all_models()[::2]
    assert len(sim.models)==len(SEEDS)
    parent=q.load(BOOK)
    result=dict(plan=PLAN,parent=q.sha(BOOK.read_bytes()),seeds=SEEDS)
    for split in SPLITS:
        env.setup(split)
        c.views=[AnswerFrame(c.views[0])]
        with get_context('fork').Pool(14) as pool:
            paths=pool.map(sim.live,c.p.ds,chunksize=6)
        raw=binary(paths)
        base=q.load(env.STORE/('repeated-'+split+'.json'))
        assert q.sha(binary(base))==parent[split]['sha256']
        for (w,paths_new),(n,paths_old) in zip(paths,base,strict=True):
            assert w==n
            for j,trace in enumerate(paths_new):
                prior=paths_old[4*(j//2)+j%2]
                assert trace[:2]==prior[:2]
        (STORE/(split+'.json')).write_bytes(raw)
        result[split]=dict(episodes=len(paths),sha256=q.sha(raw))
        print(split,result[split],flush=True)
    SEALED.write_text(json.dumps(result,indent=2)+'\n')
