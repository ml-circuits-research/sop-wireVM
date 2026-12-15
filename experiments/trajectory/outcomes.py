"""Convert already frozen proposals to a numeric paired ledger. No fitting."""
from collections import defaultdict
import csv
import gzip
import io
import json
import os
from pathlib import Path

import numpy as np

from prefixes import OUT, HERE, PLAN, VIEWS, SPLITS, SEEDS, label, source, timeline, sha
from wirevm.tools.trajectory import coordinates
from experiments.e37_planning.export import publish


ALL = VIEWS + ('cleared',)
HEAD = ('dialogue', 'turn', 'new', 'goal', 'binds', 'available', 'transactional',
        'read', 'pair', 'strict') + tuple(f'{v}_{s}' for v in ALL for s in SEEDS)


def fetch(name, expected):
    sub = Path('dataset')/'toolVSS'/(name+'-v1')
    base = Path(os.getenv('SOP_LLM_DATASET', '../sop-llm-dataset'))/sub
    manifest = gzip.decompress((base/'manifest.csv.gz').read_bytes())
    assert manifest == (sub/'manifest.csv').read_bytes()
    assert sha(manifest) == expected
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        raw = gzip.decompress((base/part['part']).read_bytes())
        assert sha(raw) == part['sha256_uncompressed']
        assert raw.count(b'\n') == int(part['records'])+1 <= 1000
        yield from csv.DictReader(io.StringIO(raw.decode()))


def verified_reads(split):
    # Prior executions were checked through consult, remind, say, halt and rereading.
    prior = json.loads((HERE.parent/'effects/provenance.json').read_text())
    info = prior['results'][split]['ledger']
    readings = {}
    for row in fetch('provenance-'+split, info['manifest']):
        ask = int(row['count']) > 0
        good = int(row['isolated_0_correct'])
        wrong = int(row['isolated_0_wrong'])
        spoken = int(row['isolated_0_spoken'])
        assert good + wrong == spoken
        code = (2 if good else 3 if wrong else 1) if ask else (4 if spoken else 0)
        readings[row['dialogue'], int(row['turn'])] = code
    assert len(readings) == info['rows']
    return readings


def match(rows, keys, name):
    buckets = defaultdict(list)
    for i, key in enumerate(keys):
        buckets[key].append(i)
    used = set()
    pair = 0
    for i, (row, k) in enumerate(zip(rows, keys, strict=True)):
        if row['dialogue'] in used:
            continue
        for j in buckets[k]:
            other = rows[j]
            if (j > i and other['dialogue'] not in used and other['dialogue'] != row['dialogue']
                    and row['goal'] != other['goal']):
                pair += 1
                used.update((row['dialogue'], other['dialogue']))
                row[name] = other[name] = pair
                break
    return pair


def frozen():
    record = json.loads((HERE/'frozen.json').read_text())
    bindings = json.loads((HERE/'bindings.json').read_text())
    assert record['protocol'] == PLAN
    for split in SPLITS[1:]:
        locked = record['held'][split]
        info = bindings[split]
        assert sha((OUT/f'{split}-frozen.npz').read_bytes()) == locked['sha256']
        assert sha((OUT/(split+'-bindings.json')).read_bytes()) == info['sha256']
        assert all(locked['inputs'][k] == v for k, v in info['inputs'].items())
        assert info['keys'] == locked['inputs']['keys']
    return bindings


def outcomes(split, seen, info):
    with np.load(OUT/f'{split}-frozen.npz', allow_pickle=False) as params:
        decisions = {k: v.tolist() for k, v in params.items()}
    witnesses = json.loads((OUT/(split+'-bindings.json')).read_bytes())
    reads = verified_reads(split)
    catalog, dialogues = source(split)
    frames = coordinates(catalog)
    rows, keys, collision, strict = [], [], [], []
    for name, turns in dialogues:
        for i, (before, _), u, old in timeline(turns):
            if not old:
                continue
            opts = frames[old[0]]
            idx = len(rows)
            proposals = witnesses[idx]
            assert len(opts) == len(proposals)
            keys.append((name, i))
            collision.append((u, old))
            strict.append((u, old, before))
            next_call = turns[i+1][1]
            target = label(opts, next_call)
            binds, available, transactional = 0, 0, 0
            for j, (method, proposal) in enumerate(zip(opts, proposals, strict=True), 2):
                if method.transactional:
                    transactional |= 1 << j
                if proposal is None:
                    continue
                assert tuple(proposal[0]) == method.name
                args = {field: v for field, v, step, _ in proposal[1] if step <= i}
                assert set(method.required) <= args.keys() <= set(method.required+method.optional)
                assert len(args) == len(proposal[1])
                available |= 1 << j
                if target == j:
                    binds = int(args == next_call[1])
            preds = {k: values[idx] for k, values in decisions.items()}
            assert all(0 <= p < len(opts)+2 for p in preds.values())
            rows.append(dict(dialogue=name, turn=i, new=int(old[0] not in seen), goal=target,
                             binds=binds, available=available, transactional=transactional,
                             read=reads.pop((name, i), -1), pair=0, strict=0, **preds))
    assert not reads and len(keys) == len(witnesses) == len(set(keys))
    assert sha(json.dumps(keys).encode()) == info['keys']
    match(rows, collision, 'pair')
    match(rows, strict, 'strict')
    return rows


def ledgers(write):
    both = frozen()
    seen = set(coordinates(source('train')[0]))
    for split, info in both.items():
        rows = outcomes(split, seen, info)
        label_ = 'trajectory-'+split
        if write:
            values = [tuple(row[k] for k in HEAD) for row in rows]
            digest = publish('toolVSS/'+label_+'-v1', HEAD, values)
            assert values == [tuple(r[k] if k == 'dialogue' else int(r[k]) for k in HEAD)
                              for r in fetch(label_, digest)]
        else:
            digest = None
        yield split, rows, digest
