"""Cross-fitted movement and binder predictions inside the training split."""
from collections import Counter
from pathlib import Path
import json
import os

import numpy as np

from prefixes import OUT, SEEDS, sha, source, read, timeline
from wirevm.tools import discourse as m
from binder import side, observations, aliases, metadata
from calendar_frame import framed

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ['C'])
PLAN = sha((HERE/'protocol.md').read_bytes())
DIRECT = OUT/'direct'
SEED = SEEDS[0]


def split_rows():
    schema, rows = source('train')
    groups = np.array([side(n) for n, _ in rows])
    info = []
    for held in (0, 1):
        names = [n for n, _ in rows if side(n) != held]
        assert len(set(names)) == len(names)
        info.append(dict(held=held, fit=len(names), sha256=sha(json.dumps(names).encode())))
    return schema, rows, groups, info


def movement():
    import torch
    from learn import arrays, fit, restore
    _, rows, groups, info = split_rows()
    tensors, ref = arrays('train', folder=DIRECT)
    keys = [(n, i) for n, turns in rows for i, _, _, old in timeline(turns) if old]
    assert ref['reader'] == 'spacy-direct-en_core_web_lg'
    assert ref['keys'] == sha(json.dumps(keys).encode())
    assert len(groups) == len(tensors['series'])
    active = (tensors['series'][:, :, 2] > 0).cpu().numpy()
    saved = np.full((*active.shape, tensors['masks'].shape[1]), np.nan, dtype=np.float32)
    device = tensors['series'].device
    for held in (0, 1):
        folder = CACHE/str(held)
        folder.mkdir(exist_ok=True)
        train = dict(tensors)
        for key in ('series', 'targets'):
            train[key] = tensors[key][torch.as_tensor(groups != held, device=device)]
        report = fit(train, 'trajectory', SEED, folder)
        info[held]['training'] = report
        fits = {'trajectory': {'fits': {str(SEED): report}}}
        net = restore(fits, 'trajectory', SEED, tensors, folder)
        with torch.inference_mode():
            for ids in torch.as_tensor(np.flatnonzero(groups == held), device=device).split(256):
                saved[ids.cpu().numpy()] = net(tensors, ids, 'trajectory').cpu().numpy()
    assert np.isfinite(saved).all()
    target = CACHE/'move-train.npy'
    np.save(target, saved[active])
    report = dict(protocol=PLAN, folds=info, inputs=ref, predictions=sha(target.read_bytes()))
    (HERE/'movement.json').write_text(json.dumps(report, indent=2)+'\n')


def learn_binders():
    from experiments.discourse.fit import train
    schema, rows, groups, info = split_rows()
    syntax, inputs = read(rows)
    assert inputs['reader'] == 'spacy-direct-en_core_web_lg'
    methods = {k.name:k for k in m.contracts(schema)}
    for held in (0, 1):
        training = [row for row, fold in zip(rows, groups, strict=True) if fold != held]
        # Preserve the original binder's internal dictionary separation. A second
        # independent bit is required since the outer bit is constant here.
        halves = {n: (int(sha(n.encode()), 16) >> 1) % 2 for n, _ in training}
        counts = [sum(aliases([(n,t) for n,t in training if halves[n] == b]), Counter()) for b in (0,1)]
        vocabs = [m.make_lexicon(schema, c) for c in counts]
        codecs = [framed(c, schema) for c in counts]
        from wirevm.tools.trajectory import coordinates
        menus = coordinates(schema)
        examples = []
        for name, turns in training:
            half = 1-halves[name]
            for i, menu, state in observations(turns, syntax, menus, vocabs[half], codecs[half]):
                call = turns[i+1][1]
                if call and call[0][0] == menu[0].service:
                    for links, features in state.bindings(methods[call[0]]):
                        witness = links[-1]
                        examples.append([int(call[1].get(witness.field) == witness.value), *features])
        data = np.array(examples, np.float32)
        learned = train(data[:,1:], data[:,0].astype(np.uint8), 'bind')
        merged = counts[0]+counts[1]
        learned['aliases'] = np.asarray(json.dumps(metadata(merged), separators=(',', ':')).encode())
        folder = CACHE/str(held)
        folder.mkdir(exist_ok=True)
        target = folder/'binder.npz'
        np.savez_compressed(target, **learned)
        info[held].update(rows=len(examples), aliases=len(merged), model=sha(target.read_bytes()))
        print(info[held], flush=True)
    report = dict(protocol=PLAN, folds=info, inputs=inputs)
    (HERE/'binders.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    import sys
    dict(movement=movement, binders=learn_binders)[sys.argv[1]]()
