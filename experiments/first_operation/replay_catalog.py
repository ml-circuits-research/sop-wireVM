"""Replay a single observed prefix at a time, with the portable CPU destination estimator."""
from time import monotonic
import json
import numpy as np
import torch

from panel import HERE,OUT,POPULATIONS,load,sha,MODES
from wirevm.tools.catalog_model import CatalogModel

if __name__=='__main__':
    torch.set_num_threads(1)
    path = HERE.parents[1]/'models/toolVSS/destination.npz'
    key = sha(path.read_bytes())
    assert key==load(HERE/'fit.json')['fits']['anticipation']['sha256']
    net = CatalogModel.load(path)
    report = dict(sha256=key,bytes=path.stat().st_size)
    for split in POPULATIONS:
        fn = OUT/(split+'.npz')
        meta = load(HERE/('social.json' if split=='soda' else split+'.json'))
        assert sha(fn.read_bytes())==meta['sha256']
        path = OUT/(split+'-moves.json')
        assert sha(path.read_bytes())==load(HERE/'frozen.json')['moves'][split]
        expected = np.asarray(load(path))[:,MODES.index('anticipation')]
        with np.load(fn,allow_pickle=False) as pkg:
            series = torch.from_numpy(pkg['series']).long()
            data = [torch.from_numpy(pkg[k]) for k in ('points','matches','desc','frames')]
        actual = []
        begin = monotonic()
        with torch.inference_mode():
            for dialog in series:
                for i in range(1,int(dialog[:,1].count_nonzero())+1):
                    rank,ready = net(dialog[None,:i],*data)
                    choice,now = net.choose(rank[:,-1],ready[:,-1])
                    actual.append((int(choice),int(now)))
        report[split] = dict(turns=len(actual),seconds=round(monotonic()-begin,2),
                           different=int((np.asarray(actual)!=expected).any(axis=1).sum()))
        print(split,report[split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
