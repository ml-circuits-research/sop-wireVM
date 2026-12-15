"""Matched 24-dimensional neural classifiers. Read only the training labels during fitting."""
from collections import Counter,defaultdict
from functools import lru_cache
import sys,json
import numpy as np
from move_data import P,WORK,SPLITS,get,published,digest,textdata
from wirevm.corpus import multiline
from wirevm.tools import open_move

SEED = 76001
ARMS = ['current','state']


@lru_cache(maxsize=1)
def readings():
    spec = json.loads((P/'read.json').read_text())
    return {r['utterance']:multiline(r['syntax']) if r['syntax'] else None
            for r in published(spec['domain'],spec['sha'])}


def query(text):
    return [readings()[s] for s in textdata.sentences(text)]


def inputs(rows,arm):
    return [open_move.features(query(r['utterance']),r['previous'].split('+') if arm!='current' else (),lexical=arm=='words')
            for r in rows]


def fit(rows,names,arm):
    import torch
    from torch import nn
    torch.manual_seed(SEED)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    ids = inputs(rows,arm)
    valid = [j for j,v in enumerate(ids) if v]
    labels = torch.tensor([names.index(r['target']) for r in rows])
    lookup = nn.EmbeddingBag(open_move.BINS,24,mode='sum')
    layers = nn.Sequential(nn.Linear(24,48),nn.ReLU(),nn.Linear(48,len(names)))
    params = [*lookup.parameters(),*layers.parameters()]
    nn.init.normal_(lookup.weight,std=.08)
    optim = torch.optim.AdamW(params,lr=.004)
    losses = []
    orders = []
    rng = np.random.default_rng(SEED)
    for epoch in range(6):
        order = rng.permutation(valid)
        orders.append(digest(order.tobytes()))
        total = 0.
        for start in range(0,len(order),256):
            js = order[start:start+256]
            values,offsets = [],[]
            for j in js:
                offsets.append(len(values))
                values.extend(ids[j])
            hidden = lookup(torch.tensor(values),torch.tensor(offsets))
            loss = nn.functional.cross_entropy(layers(hidden),labels[js])
            optim.zero_grad()
            loss.backward()
            optim.step()
            total += loss.item()*len(js)
        losses.append(total/len(valid))
        print(arm,epoch+1,losses[-1],flush=True)
    path = P/(arm+'.npz')
    save = lambda p:p.detach().numpy().astype(np.float16)
    np.savez_compressed(path,table=save(lookup.weight),hidden=save(layers[0].weight),output=save(layers[2].weight),
                        first_bias=layers[0].bias.detach().numpy(),last_bias=layers[2].bias.detach().numpy(),
                        names=np.asarray(names),**({'lexical':np.array(True)} if arm=='words' else {}))
    return dict(loss=losses,usable=len(valid),orders=orders,parameters=sum(p.numel() for p in params),
                bytes=path.stat().st_size,sha=digest(path.read_bytes()))


def main():
    rows = list(get('train'))
    names = sorted({r['target'] for r in rows})
    stats = {arm:fit(rows,names,arm) for arm in ARMS}
    assert stats['current']['orders']==stats['state']['orders']
    stats.update(classes=len(names),train=len(rows))
    dest = P/'training.json'
    if dest.exists():
        assert json.loads(dest.read_text())==stats
    dest.write_text(json.dumps(stats,indent=2)+'\n')
    print(stats['classes'],stats['state']['parameters'])


if __name__=='__main__':
    main()
