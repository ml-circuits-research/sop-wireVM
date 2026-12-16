"""Build deployment-equivalent proposal reviews, with no targets at evaluation time."""
from collections import Counter
import json
import numpy as np

from binder import side, inference
from calendar_frame import framed
from folds import HERE, CACHE, PLAN, DIRECT, SEED
from prefixes import OUT, HERE as PREVIOUS, source, read, timeline, sha
from wirevm.tools import trajectory as t, discourse as m, obligations as o


def load_json(file):
    return json.loads(file.read_text())


def held_logits(split):
    import torch
    from learn import arrays, restore
    ref = load_json(PREVIOUS/'readers-frozen.json')
    data, info = arrays(split)
    assert ref['held'][split]['rvss'] == info
    fit = {'trajectory': ref['training']}
    net = restore(fit, 'trajectory', SEED, data, folder=DIRECT)
    parts = []
    with torch.inference_mode():
        for ix in torch.arange(len(data['series']),device=data['series'].device).split(256):
            parts.append(net(data, ix, 'trajectory')[data['series'][ix,:,2] > 0].cpu().numpy())
    logits = np.concatenate(parts)
    locked = OUT/(split+'-readers.npz')
    assert sha(locked.read_bytes()) == ref['held'][split]['choices']
    with np.load(locked, allow_pickle=False) as d:
        np.testing.assert_array_equal(logits.argmax(axis=1), d['direct_rvss_'+str(SEED)])
    return logits, info


def setup(catalog, split, rows, extension=None):
    if split == 'train':
        bind = load_json(HERE/'binders.json')
        move = load_json(HERE/'movement.json')
        assert bind['protocol'] == move['protocol'] == PLAN
        fit = {}
        for i in (0,1):
            names = [n for n, _ in rows if side(n) != i]
            assert sha(json.dumps(names).encode()) == bind['folds'][i]['sha256'] == move['folds'][i]['sha256']
            fit[i] = CACHE/str(i)/'binder.npz', bind['folds'][i]['model']
        decision = CACHE/'move-train.npy'
        assert sha(decision.read_bytes()) == move['predictions']
        logits, ref = np.load(decision), move['inputs']
        assert ref['digest'] == bind['inputs']['digest']
        prior = None
    else:
        previous = load_json(PREVIOUS/'readers-frozen.json')
        fit = {0: (DIRECT/'framed.npz', previous['binder']['sha256'])}
        logits, ref = held_logits(split)
        record = DIRECT/(split+'-infer-rvss.json')
        assert sha(record.read_bytes()) == previous['held'][split]['direct_rvss']
        prior = json.loads(record.read_bytes())
    kits = {}
    for i,(file,digest) in fit.items():
        assert sha(file.read_bytes()) == digest
        with np.load(file, allow_pickle=False) as params:
            lexicon, rank = inference(params, catalog)
            counts = Counter({(tuple(span), k, v): n for span,k,v,n in json.loads(params['aliases'].item())})
            kits[i] = lexicon, rank, (extension or framed)(counts, catalog)
    return kits, logits, ref, prior


def inspect_batch(tasks, scorer):
    edges = []
    offsets = [0]
    for _, state, contract, _ in tasks:
        edges.extend(row for _, row in state.bindings(contract))
        offsets.append(len(edges))
    scores = scorer(edges)
    for (key, state, contract, logits), lo, hi in zip(tasks, offsets[:-1], offsets[1:], strict=True):
        yield key, contract, o.inspect(state, contract, logits, scores[lo:hi])


def proposals(split, extension=None):
    catalog, rows = source(split)
    kits, logits, ref, prior = setup(catalog, split, rows, extension)
    syntax, inputs = read(rows)
    assert inputs['digest'] == ref['digest'] and inputs['reader'] == ref['reader']
    menus = t.coordinates(catalog)
    batches = {i:[] for i in kits}
    keys, answers, result = [], {}, []
    for name, turns in rows:
        fold = side(name) if split == 'train' else 0
        vocab, scorer, codec = kits[fold]
        history = []
        for i, (before, call), user, old in timeline(turns):
            if i:
                history.append(t.event(i-1, before, syntax[before], vocab, 'SYSTEM', call, codec))
            history.append(t.event(i, user, syntax[user], vocab, 'USER', codec=codec))
            if not old:
                continue
            pos = len(keys)
            keys.append((name, i))
            menu = menus[old[0]]
            scores = logits[pos, :len(menu)+2]
            direction = int(scores.argmax())
            if direction < 2:
                continue
            c = menu[direction-2]
            batches[fold].append((pos, m.Position(history, t.vocabulary()), c, scores))
            if split == 'train':
                answers[pos] = turns[i+1][1]
        if len(batches[fold]) >= 512:
            result.extend(inspect_batch(batches[fold], scorer))
            batches[fold] = []
    for fold, tasks in batches.items():
        result.extend(inspect_batch(tasks, kits[fold][1]))
    result.sort(key=lambda entry: entry[0])
    assert len(keys) == len(logits) and sha(json.dumps(keys).encode()) == ref['keys']
    if prior is not None and extension is None:
        for pos, contract, review in result:
            p = review.proposal
            available = prior[pos][int(logits[pos].argmax())-2]
            actual = [list(p.name), [[l.field, l.value, l.step, l.act] for l in p.bindings]] if p else None
            assert available == actual
    return result, keys, answers


def train():
    from experiments.discourse.fit import train as trees
    result, keys, answers = proposals('train')
    complete, roles = [], []
    report = dict(protocol=PLAN, observations=len(keys), selected=len(result))
    for pos, c, r in result:
        correct, gaps = o.targets(r, c, answers[pos])
        if r.proposal:
            complete.append([correct, *r.features])
        if gaps is not None:
            for k, x in zip(r.roles, r.evidence, strict=True):
                roles.append([k in gaps, *r.features, *x])
    params = {}
    for name, samples in [('whole', complete), ('gap', roles)]:
        a = np.asarray(samples, np.float32)
        report[name] = dict(total=len(a), positives=int(a[:,0].sum()), features=a.shape[1]-1)
        params.update(trees(a[:,1:], a[:,0].astype(np.uint8), name))
    path = CACHE/'obligations.npz'
    np.savez_compressed(path, **params)
    report.update(bytes=path.stat().st_size, sha256=sha(path.read_bytes()))
    print(report, flush=True)
    (HERE/'fit.json').write_text(json.dumps(report, indent=2)+'\n')


def freeze():
    report = load_json(HERE/'fit.json')
    file = CACHE/'obligations.npz'
    assert report['protocol'] == PLAN and sha(file.read_bytes()) == report['sha256']
    with np.load(file, allow_pickle=False) as d:
        model = o.EvidenceCheck(d)
    locked = dict(protocol=PLAN, weights=report['sha256'], held={})
    for split in ('dev', 'test'):
        proposals_, keys, answers = proposals(split)
        assert not answers
        scores = model.batch([r for pos, c, r in proposals_])
        decisions = []
        for (pos, c, r), (confidence, gaps) in zip(proposals_, scores, strict=True):
            decisions.append(dict(key=keys[pos], method=c.name, fields=r.roles, holes=r.holes,
                                  values={k:l.value for k,l in r.identified.items()}, complete=bool(r.proposal),
                                  transaction=c.transactional, motion=r.motion, product=r.product,
                                  confidence=confidence, support=r.confidence, gaps=gaps.tolist()))
        raw = json.dumps(decisions, separators=(',', ':')).encode()
        (CACHE/(split+'-scores.json')).write_bytes(raw)
        locked['held'][split] = dict(keys=sha(json.dumps(keys).encode()), selected=len(decisions),
                                     observations=len(keys), sha256=sha(raw))
        print(split, len(decisions), len(keys), flush=True)
    (HERE/'frozen.json').write_text(json.dumps(locked, indent=2)+'\n')


if __name__ == '__main__':
    import sys
    dict(train=train, freeze=freeze)[sys.argv[1]]()
