"""Project recorded prefixes onto the same movements before exposing target calls."""
import json
from pathlib import Path
import os

import numpy as np
from binder import observations
from folds import CACHE
from prefixes import read, source, sha, HERE as PARENT, SPLITS
from reviews import load_json, setup, inspect_batch
from wirevm.tools import trajectory as t, obligations as o, role_transfer as tr

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['T'])
PLAN = sha((HERE/'protocol.md').read_bytes())
WEIGHTS = Path('models/toolVSS/obligations.npz')
BINDER = CACHE.parent/'direct/framed.npz'


def fit_types():
    cfg = load_json(PARENT/'readers-frozen.json')
    assert sha(BINDER.read_bytes()) == cfg['binder']['sha256']
    with np.load(BINDER,allow_pickle=False) as d:
        rows = json.loads(d['aliases'].item())
    return tr.UnitVocabulary.learn((span,k,v) for span,k,v,count in rows)


def project(split, units, check):
    schema, ds = source(split)
    setup_, logits, info, _ = setup(schema,split,ds)
    vocab, binder, codec = setup_[0]
    roles = units.extend(schema)
    extended = tr.ExtendingCodec(codec,roles)
    syntax, meta = read(ds)
    assert all(info[k] == v for k,v in meta.items())
    menus = t.coordinates(schema)
    selected, keys, pending = [], [], []
    for name, turns in ds:
        for i, menu, state in observations(turns,syntax,menus,vocab,extended):
            pos = len(keys)
            keys.append((name,i))
            scores = logits[pos,:len(menu)+2]
            move = int(scores.argmax())
            if move >= 2:
                pending.append((pos,state,menu[move-2],scores))
        if len(pending) >= 512:
            selected.extend(inspect_batch(pending, binder))
            pending = []
    selected.extend(inspect_batch(pending, binder))
    assert sha(json.dumps(keys).encode()) == info['keys']
    decisions = []
    for (pos,c,review), (p,_) in zip(selected, check.batch([r for _,_,r in selected]),strict=True):
        values = {k:l.value for k,l in review.identified.items()}
        sources = {k:(l.step,l.span,l.act) for k,l in review.identified.items() if k in roles and l.span}
        assert all(step <= keys[pos][1] and act in ('@user','@system') for step, span, act in sources.values())
        decisions.append(dict(key=keys[pos], method=c.name, values=values, sources=sources, holes=review.holes,
                              complete=bool(review.proposal), ready=p >= .5))
    raw = json.dumps(decisions,separators=(',',':')).encode()
    (OUT/(split+'.json')).write_bytes(raw)
    report = dict(roles=roles,keys=info['keys'],selected=len(selected),sha256=sha(raw))
    print(split,report,flush=True)
    return report


if __name__ == '__main__':
    ref = load_json(HERE.parent/'obligations/frozen.json')
    assert sha(WEIGHTS.read_bytes()) == ref['weights']
    with np.load(WEIGHTS,allow_pickle=False) as params:
        check = o.EvidenceCheck(params)
    learned = fit_types()
    result = dict(protocol=PLAN, observed=len(learned.observed), learned=learned.shared,
                  binder=sha(BINDER.read_bytes()), review=ref['weights'])
    print(result,flush=True)
    result['held'] = {s:project(s,learned,check) for s in SPLITS[1:]}
    (HERE/'frozen.json').write_text(json.dumps(result, indent=2)+'\n')
