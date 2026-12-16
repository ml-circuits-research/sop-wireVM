"""Reconstruct observed prefixes one turn at a time with the first fixed fit."""
import json
from pathlib import Path
from time import monotonic
from zipfile import ZIP_STORED, ZipFile, ZipInfo
import io
import numpy as np

from binder import inference
from prefixes import HERE, OUT, SEEDS, SPLITS, source, read, timeline, sha
from outcomes import frozen
from wirevm.tools import trajectory as t
from wirevm.tools.discourse import fields
from wirevm.tools.value_frames import Codec, units


def package(frame, target, transfer=False):
    tag = 'framed' if frame else 'binder'
    meta = json.loads((HERE/(tag+'.json')).read_text())
    info = json.loads((HERE/'frozen.json').read_text())
    seed = SEEDS[0]
    fit = info['fits']['trajectory']['fits'][str(seed)]
    directory = OUT
    if transfer:
        assert frame
        directory = OUT/'direct'
        crossed = json.loads((HERE/'readers-frozen.json').read_text())
        meta = crossed['binder']
        fit = crossed['training']['fits'][str(seed)]
    selector = (directory/f'trajectory-{seed}.npz').read_bytes()
    binder = (directory/(tag+'.npz')).read_bytes()
    assert sha(selector) == fit['sha256'] and sha(binder) == meta['sha256']
    spec = dict(typed=frame, seed=seed, version=1, reader=meta['train']['reader'])
    if transfer:
        spec.update(training_reader=spec['reader'], reader=info['fits']['trajectory']['train']['reader'])
    with ZipFile(target, 'w', compression=ZIP_STORED) as z:
        for filename, content in (('manifest.json', json.dumps(spec)), ('selector.npz', selector),
                                  ('binder.npz', binder)):
            z.writestr(ZipInfo(filename), content)


def open_session(file, schema, year=None):
    with ZipFile(file) as z:
        spec = json.loads(z.read('manifest.json'))
        assert spec['version'] == 1
        with np.load(io.BytesIO(z.read('selector.npz')), allow_pickle=False) as pkg:
            selector = t.Trajectory(pkg)
        with np.load(io.BytesIO(z.read('binder.npz')), allow_pickle=False) as pkg:
            lexicon, binder = inference(pkg, schema)
            codec = None
            if spec['typed']:
                types, _ = units([(tuple(span), k, v) for span, k, v, _ in json.loads(pkg['aliases'].item())])
                codec = Codec(types, fields(schema), year)
    return t.Session(schema, selector, binder, lexicon, codec)


def verify(path, split, frame=False, transfer=False):
    frozen()
    mode = 'framed' if frame else 'bindings'
    meta = json.loads((HERE/('frame-bindings.json' if frame else 'bindings.json')).read_text())
    checks = meta[mode][split] if frame else meta[split]
    year = meta['folds_and_union'][-1]['year'] if frame else None
    weights, key = OUT/f'{split}-frozen.npz', 'trajectory'
    if transfer:
        held = json.loads((HERE/'readers-frozen.json').read_text())['held'][split]
        raw = (OUT/'direct'/(split+'-infer-rvss.json')).read_bytes()
        weights, key = OUT/(split+'-readers.npz'), 'direct_rvss'
        assert sha(raw) == held[key] and sha(weights.read_bytes()) == held['choices']
    else:
        raw = (OUT/(split+'-'+mode+'.json')).read_bytes()
        assert sha(raw) == checks['sha256']
    evidence = json.loads(raw)
    with np.load(weights, allow_pickle=False) as decisions:
        choices = decisions[f'{key}_{SEEDS[0]}']
    schema, dialogues = source(split)
    syntax, obs = read(dialogues)
    assert obs == checks['inputs']
    session = open_session(path, schema, year)
    elapsed = []
    count = disagreements = issued = 0
    for _, turns in dialogues:
        session.reset()
        for i, (before, prior), user, anchor in timeline(turns):
            previous = (before, syntax[before], prior) if i else None
            now = monotonic()
            step = session.observe((user, syntax[user]), previous=previous)
            elapsed.append(monotonic()-now)
            if not anchor:
                assert step is None
                continue
            move, proposal = step
            chosen = choices[count]
            disagreements += int(chosen != move)
            expected = evidence[count][move-2] if move >= 2 else None
            if proposal:
                issued += 1
                observed = [list(proposal.name), [[l.field, l.value, l.step, l.act] for l in proposal.bindings]]
                assert observed == expected
            else:
                assert expected is None
            count += 1
    assert count == len(choices)
    return dict(decisions=count, turns=len(elapsed), disagreements=disagreements, proposals=issued,
                milliseconds=np.round(np.quantile(elapsed, [.5, .95]) * 1000, 4).tolist())


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--framed', action='store_true')
    p.add_argument('--path', type=Path)
    p.add_argument('--transfer', action='store_true')
    args = p.parse_args()
    if args.transfer:
        args.framed = True
    stem = 'transfer' if args.transfer else 'calendar' if args.framed else 'trajectory'
    dest = args.path or OUT/(stem+'.zip')
    package(args.framed, dest, args.transfer)
    record = dict(sha256=sha(dest.read_bytes()), bytes=dest.stat().st_size,
                  results={s:verify(dest, s, args.framed, args.transfer) for s in SPLITS[1:]})
    print(record, flush=True)
    name = stem+'-online.json' if args.framed else 'online.json'
    (HERE/name).write_text(json.dumps(record, indent=2)+'\n')
