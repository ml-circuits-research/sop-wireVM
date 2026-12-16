"""Replay all seed pairs under the same rules. Require byte-identical original paths."""
import json
from multiprocessing import get_context

import torch

import simulate as sim
from simulate import c,env,q,SPLITS,STORE,HERE,SEALED
from repeat_fit import all_models,DESIGN,REPEAT,SEEDS

BOOK=HERE/'repeated-sealed.json'


def binary(data):
    return json.dumps(data,separators=(',',':')).encode()


if __name__=='__main__':
    torch.set_num_threads(1)
    sim.models = all_models()
    first=q.load(SEALED)
    book=dict(design=DESIGN,fit=q.sha(REPEAT.read_bytes()),seeds=SEEDS)
    for split in SPLITS:
        env.setup(split)
        with get_context('fork').Pool(14) as pool:
            paths=pool.map(sim.live,c.p.ds,chunksize=6)
        prior=[(n,seq[:4]) for n,seq in paths]
        assert q.sha(binary(prior))==first[split]['sha256']
        data=binary(paths)
        (STORE/('repeated-'+split+'.json')).write_bytes(data)
        book[split]=dict(episodes=len(paths),sha256=q.sha(data))
        print(split,book[split],flush=True)
    BOOK.write_text(json.dumps(book,indent=2)+'\n')
