"""Archive boundary. Drop all annotations before constructing observed prefixes."""
import json
import os
from pathlib import Path

import numpy as np

from source import files, sha, text, verify
from wirevm.reading import Readings
from wirevm.tools import trajectory as t


HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get('B', '../external-data/wirevm/effects/prefix'))
SPLITS = ('train', 'dev', 'test')
PLAN = sha((HERE/'protocol.md').read_bytes())
SEEDS = (3101, 3102, 3103)
VIEWS = ('current', 'exchange', 'trajectory')
READER = json.loads((HERE.parent/'discourse/source.json').read_text())['reader']


def strip(d):
    clean = []
    for i, turn in enumerate(d['turns']):
        assert turn['speaker'] == ('USER', 'SYSTEM')[i % 2]
        call = None
        if turn['speaker'] == 'SYSTEM':
            for f in turn['frames']:
                if not f.get('service_call'):
                    continue
                assert call is None
                log = f['service_call']
                call = ((f['service'], log['method']), log['parameters'], f.get('service_results', []))
        clean.append((text(turn), call))
    assert len(clean) % 2 == 0
    return d['dialogue_id'], clean


def source(split):
    catalog = []
    dialogues = []
    for _, name, group in files((split,)):
        if name == 'schema.json':
            catalog.extend(group)
        else:
            dialogues.extend(map(strip, group))
    assert len({k for k, _ in dialogues}) == len(dialogues)
    return catalog, sorted(dialogues)


def read(dialogues, warm=False, user_only=False):
    engine = os.environ.get('TRAJECTORY_READER', 'rvss')
    reader = Readings(engine)
    expected = {'rvss': READER, 'spacy-direct': 'spacy-direct-en_core_web_lg'}
    assert reader.cache_key == expected[engine]
    words = sorted({u for _, turns in dialogues for i, (u, _) in enumerate(turns)
                    if i % 2 == 0 or not user_only})
    if warm:
        missing = [w for w in words if w not in reader.known]
        for i in range(0, len(missing), 9000):
            reader.read(missing[i:i+9000], jobs=14, chunk=650)
            print('added', reader.fresh, 'of', len(missing), flush=True)
    syntax = {s: reader.known[s] for s in words}
    identity = sha(json.dumps(list(syntax.items())).encode())
    return syntax, dict(archive=verify(), reader=reader.cache_key, digest=identity,
                        surfaces=len(words), unreadable=sum(not x for x in syntax.values()))


def label(methods, call):
    if call is None:
        return 0
    if call[0][0] != methods[0].service:
        return 1
    return 2 + [c.name for c in methods].index(call[0])


def timeline(turns):
    """Yield the observation before advancing to any next reply."""
    old = None
    for i in range(0, len(turns), 2):
        observed = turns[i-1] if i else (None, None)
        if observed[1]:
            old = observed[1][0]
        yield i, observed, turns[i][0], old


def prepare(split, warm=False, user_only=False):
    schema, dialogues = source(split)
    syntax, info = read(dialogues, warm, user_only)
    methods = t.coordinates(schema)
    frames = [c.name for cs in methods.values() for c in cs]
    frame_id = {m: i+1 for i, m in enumerate(frames)}
    ids = {s: i+1 for i, s in enumerate(syntax)}
    width = 2*t.WIDTH
    vectors = np.zeros((len(ids)+1, width), np.float32)
    for word, idx in ids.items():
        vectors[idx] = t.point(syntax[word])
    n = max(len(opts)+2 for opts in methods.values())
    masks = np.zeros((len(frames)+1, n), bool)
    desc = np.zeros((len(frames)+1, n, width), np.float32)
    contexts = np.zeros((len(frames)+1, n, t.local_frame(methods[frames[0][0]], frames[0]).shape[1]), np.float32)
    for m, idx in frame_id.items():
        opts = methods[m[0]]
        end = len(opts)+2
        desc[idx, :end] = t.menu_points(opts)
        contexts[idx, :end] = t.local_frame(opts, m)
        masks[idx, :end] = True
    steps = max(len(turns)//2 for _, turns in dialogues)
    series = np.zeros((len(dialogues), steps, 3), np.int32)
    targets = np.full(series.shape[:2], -100, np.int32)
    keys = []
    for di, (dialogue, turns) in enumerate(dialogues):
        for i, (before, _), u, previous in timeline(turns):
            j = i//2
            series[di, j] = (0 if not i or user_only else ids[before], ids[u], frame_id.get(previous, 0))
            if not previous:
                continue
            keys.append((dialogue, i))
            if split == 'train':
                targets[di, j] = label(methods[previous[0]], turns[i+1][1])
    assert len(keys) == int((series[:, :, 2] != 0).sum())
    assert (targets != -100).sum() == (len(keys) if split == 'train' else 0)
    info.update(dialogues=len(dialogues), steps=steps, decisions=len(keys),
                keys=sha(json.dumps(keys).encode()), contracts=len(frames))
    arrays = dict(vectors=vectors, masks=masks, desc=desc, contexts=contexts, series=series, targets=targets)
    info['inputs'] = sha(b''.join(bytes.fromhex(sha(v.tobytes())) for v in arrays.values()))
    tag = split + ('-user' if user_only else '')
    np.savez(OUT/(tag+'.npz'), **arrays)
    (OUT/(tag+'.json')).write_text(json.dumps(info, indent=2)+'\n')
    print(tag, info, flush=True)


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--warm', action='store_true')
    p.add_argument('--user-only', action='store_true')
    p.add_argument('splits', nargs='+', choices=SPLITS)
    args = p.parse_args()
    for name in args.splits:
        prepare(name, args.warm, args.user_only)
