"""Check real repeated keys, including exact duplicates, beyond the short first-reply sample."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random

from composition import compare
from refs import relative, rows
from wirevm import literals, vss
from wirevm.compose import Compose
from wirevm.decode_vsa import Prefix
from wirevm.sop import parse


def sample():
    buckets = defaultdict(list)
    for sop in sorted(set(rows('soda-spacy-v1', 'test'))):
        ws = parse(sop)
        groups = []
        for name, slots in relative(ws):
            values = defaultdict(list)
            for key, kind, value in slots:
                values[key].append((kind, value))
            groups.extend(g for g in values.values() if len(g) > 1)
        if not groups:
            continue
        category = ('duplicates' if any(len(g) > len(set(g)) for g in groups)
                    else '3plus' if max(map(len, groups)) >= 3 else 'pairs')
        buckets[category].append(sop)
    rng = random.Random(1)
    return {k: rng.sample(pool, min(len(pool), 256)) for k, pool in buckets.items()}


def measure(decoder, cases):
    result = Counter(sentences=len(cases))
    for sop in cases:
        targets = list(relative(parse(sop)))
        if len(targets) > decoder.limit:
            result['over_limit'] += 1
            continue
        points = decoder.enc.sentence(sop)
        if decoder.enc.mode == 'wireVSS':
            state = Prefix(decoder.enc)
            out = []
            for point in points:
                if decoder.stopped(point, state):
                    break
                hit = decoder.wire(point, state)
                if not hit:
                    break
                out.append(hit[0])
                state.append(*hit[0], hit[1])
        else:
            out = decoder.circuit(points[0]) or []
        for i, target in enumerate(targets):
            compare(result, target, out[i] if i < len(out) else None, False, decoder)
    for key in ('new', 'new_exact'):
        result.pop(key, None)
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--models', type=Path, required=True)
    ap.add_argument('--mode', required=True)
    args = ap.parse_args()
    enc, net = vss.load(args.models / (args.mode+'.zip'))
    decoder = Compose(enc, net, literals.load(args.models / 'literals.zip'))
    print(json.dumps({k: measure(decoder, cases) for k, cases in sample().items()}, indent=2))
