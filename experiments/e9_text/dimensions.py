"""Oracle unbinding with known position, wire type, key and cardinality. No trained predictor."""
from collections import Counter, defaultdict
import json
import random
import sys

import numpy as np
import torch

from refs import rows, relative
from wirevm import reading, vss
from wirevm.sop import parse, STR, REF

DATA = 'soda-spacy-v1'
BINS = [(1, 3), (4, 7), (8, 15), (16, 10000)]


def sample():
    lex = sorted({piece.lower() for sop in set(rows(DATA, 'train')) for w in parse(sop)
                  for _, text in w.strings() for piece in text.split()})
    pool = defaultdict(list)
    for sop in sorted(set(rows(DATA, 'test'))):
        n = len(parse(sop))
        pool[next(lo for lo, hi in BINS if lo <= n <= hi)].append(sop)
    rng = random.Random(1)
    return lex, {lo: rng.sample(pool[lo], min(len(pool[lo]), 192)) for lo, _ in BINS}


def measure(enc, sentences, ids, dictionary):
    stats = Counter(sentences=len(sentences))
    queries, targets = [], []

    def flush():
        if queries:
            x = torch.as_tensor(np.asarray(queries, dtype='f'), device=vss.DEVICE)
            scores, indices = (x @ dictionary.T).topk(2)
            hit = (scores[:, 0] > scores[:, 1]) & (indices[:, 0] == torch.tensor(targets, device=vss.DEVICE))
            stats['word_ok'] += int(hit.sum())
            queries.clear()
            targets.clear()

    for sop in sentences:
        wires = list(relative(parse(sop)))
        points = enc.sentence(sop)
        stats['wires'] += len(wires)
        for i, (name, slots) in enumerate(wires):
            p = points[i] if enc.mode == 'wireVSS' else points[0]*enc.atom('pos:' + str(i))
            by_key = defaultdict(list)
            for k, kind, value in slots:
                by_key[k].append((kind, value))
            for k, values in by_key.items():
                q = p*enc.role(name, k)
                if all(kind == REF for kind, _ in values):
                    wanted = {v for _, v in values}
                    offsets = {j-i for j in range(len(wires)) if j != i}
                    if not offsets - wanted:
                        stats['ref_trivial'] += 1
                        continue
                    prefix = 'ref' if len(values) == 1 else 'multi_ref'
                    score = {d: np.dot(q, enc.atom('offset:' + str(d))) for d in offsets}
                    stats[prefix] += 1
                    stats[prefix+'_ok'] += int(min(score[d] for d in wanted) >
                                               max(score[d] for d in offsets-wanted))
                elif any(kind == STR for kind, _ in values):
                    word = values[0][1].lower().split()
                    if len(values) != 1 or len(word) != 1:
                        stats['word_complex'] += 1
                    elif word[0] not in ids:
                        stats['word_oov'] += 1
                    else:
                        stats['word'] += 1
                        queries.append(q)
                        targets.append(ids[word[0]])
                        if len(queries) == 256:
                            flush()
    flush()
    return stats


def main():
    lex, samples = sample()
    ids = {w: i for i, w in enumerate(lex)}
    schema = reading.declared_schema()
    out = dict(data=DATA, seed=1, device=vss.DEVICE, words=len(ids), bins=BINS, results=[])
    for dim in (512, 1024, 2048, 4096):
        enc = vss.Positions('wireVSS', dim)
        dictionary = torch.as_tensor(np.stack([enc.atom('word:'+w) for w in lex]), device=vss.DEVICE)
        for variant in ('offset', 'linked', 'bipolar-role', 'position-only', 'position-local'):
            position_only = variant.startswith('position-')
            enc = vss.Positions('wireVSS', dim, None if variant in ('offset', 'position-local') else schema,
                                position_only=position_only)
            if variant == 'bipolar-role':
                for name, k in enc.keys:
                    enc.keys[name, k] = enc.atom('type:'+name)*enc.atom('key:'+k)
            for enc.mode in (('circuitVSS',) if position_only else ('wireVSS', 'circuitVSS')):
                result = [measure(enc, samples[lo], ids, dictionary) for lo, _ in BINS]
                print(dim, variant, enc.mode, [(round(x['word_ok']/x['word'],3),
                      round(x['ref_ok']/x['ref'],3)) for x in result], file=sys.stderr, flush=True)
                out['results'].append(dict(dim=dim, variant=variant, mode=enc.mode, counts=result))
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
