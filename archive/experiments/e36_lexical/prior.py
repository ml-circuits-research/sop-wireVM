"""Apply E26's equal-position test to E29 and later models, with the original E26 subset."""
from pathlib import Path
import json
import sys

import numpy as np
import torch

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent/'e25_point'))
import history
import likelihood
from panel import base
from wirevm import assistant as a, distribution
from wirevm.point import load_predictor

work = base/'e36'
work.mkdir(exist_ok=True)


def original():
    with distribution.directory(base/'models/e29/wire12/8/chat.zip') as folder:
        codec, net, _ = load_predictor(folder)
    return codec, net


@torch.inference_mode()
def evaluate(tag, codec, net):
    # The old and expanded codecs share the same copy policy. Every new literal
    # has count one, so it still uses a pointer wherever that was possible.
    old = json.loads((base/'models/e16/current/vocab.json').read_text())
    assert codec.copy_values is None and all(codec.vocab[k] == v for k,v in old.items())
    assert all(codec.prefer_copy(k) for k in codec.vocab if k not in old)
    missing = {i for i,s in enumerate(codec.symbols) if s[0] == a.STR and s[1] not in old}
    pairs, scores, legacy, fixed = [], [], [], []
    def flush():
        data = likelihood.score(net,codec,[s for pair in pairs for s in pair])
        scores.extend(data.reshape(-1,2,2))
        pairs.clear()

    for pair in history.cases(codec):
        pairs.append(pair)
        legacy.append(not any(missing.intersection(ids) for _,labels in pair for _,ids,_ in labels))
        fixed.append(not any(max(src)>=0 for _,labels in pair for _,_,src in labels))
        if len(pairs)==8:
            flush()
    if pairs:
        flush()
    assert sum(legacy)==2633
    raw = np.asarray(scores)
    assert np.isfinite(raw).all()
    cost = raw[:,:,0]/raw[:,:,1]
    delta = cost[:,1]-cost[:,0]
    credit = (delta>1e-6)+.5*(np.abs(delta)<=1e-6)
    result = {}
    for key, mask in [('e26',legacy),('all',np.ones(len(legacy),dtype=bool)),('no_copy',fixed)]:
        d,c = delta[mask],credit[mask]
        result[key] = dict(n=len(c),wins=int(sum(c==1)),ties=int(sum(c==.5)),preferred=float(c.mean()),
                           gain=float(d.mean()))
    np.savez_compressed(work/(tag+'-prior.npz'),credit=credit,legacy=legacy,fixed=fixed,delta=delta)
    (root/(tag+'-prior.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(tag,result,flush=True)


if __name__=='__main__':
    torch.set_num_threads(1)
    tag = sys.argv[1]
    if tag=='wire12-8':
        evaluate(tag,*original())
    else:
        from lexical import load
        evaluate(tag,*load(tag))
