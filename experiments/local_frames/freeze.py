"""Prediction reads padded public views alone, including the forecasts before the actions."""
import json
import numpy as np
import torch
from teach import ARMS, Acquisition, packing
from collect import q, HERE, STORAGE, PROTOCOL, load

SPLITS = ('dev','test','soda')


def policies():
    info = q.load(HERE/'fit.json')
    assert info['protocol'] == PROTOCOL and info['train'] == q.sha((HERE/'train.json').read_bytes())
    for key in ARMS:
        file = STORAGE/(key+'.npz')
        assert q.sha(file.read_bytes())==info[key]['sha256']
        yield Acquisition.load(file)


@torch.inference_mode()
def seal(split):
    x,groups = load(split)
    # Only the number of actions, including abstention, enters batching.
    idx,mask = packing([len(a) for *_,nodes in groups for _,_,a in nodes])
    inputs = torch.from_numpy(x)
    assert len(x)==int(mask.sum())
    result = []
    for model in policies():
        parts = []
        for b in torch.arange(len(idx)).split(256):
            scores,forecast = model(inputs[idx[b]],mask[b])
            parts.append(torch.stack((scores[mask[b]],forecast[mask[b]].sigmoid()),1))
        result.append(torch.cat(parts).numpy())
    values = np.stack(result,axis=1)
    assert np.isfinite(values).all()
    path = STORAGE/(split+'-sealed.npy')
    np.save(path,values,allow_pickle=False)
    return dict(parent=q.sha((HERE/(split+'.json')).read_bytes()),sha256=q.sha(path.read_bytes()))


def cached(split):
    book = q.load(HERE/'frozen.json')
    assert book['protocol']==PROTOCOL and book['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert book[split]['parent']==q.sha((HERE/(split+'.json')).read_bytes())
    path = STORAGE/(split+'-sealed.npy')
    assert book[split]['sha256']==q.sha(path.read_bytes())
    return np.load(path,allow_pickle=False)


if __name__=='__main__':
    torch.set_num_threads(2)
    results = dict(protocol=PROTOCOL,fit=q.sha((HERE/'fit.json').read_bytes()))
    for split in SPLITS:
        results[split] = seal(split)
        print(split,results[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(results,indent=2)+'\n')
