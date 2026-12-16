"""Separate missing entries, whole-point decoding errors and next-point prediction errors."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import sys

import numpy as np
import torch
from torch.nn import functional as F

from refs import relative
from wirevm import corpus, vss
from wirevm.decode_vsa import DecodeVSA, Prefix, ranked
from wirevm.sop import parse

DATA = 'soda-spacy-v1'


def sample():
    pairs = [(turns[0], turns[1]) for _, split, turns in corpus.load(DATA)
             if split == 'test' and len(turns) >= 2 and all(all(t['circuits']) for t in turns)]
    return random.Random(1).sample(pairs, 768)


@torch.no_grad()
def measure(model, mode, pairs):
    enc, net = vss.load(model / (mode + '.zip'))
    decoder = DecodeVSA(enc, net, DATA, model / 'dictionary.zip')
    entries, vectors = decoder.entries, decoder.vectors
    index = {e: i for i, e in enumerate(entries)}
    stats = Counter(sentences=len(pairs), dictionary=len(index) - int(mode == 'wireVSS'))
    for prompt, reply in pairs:
        sop = reply['circuits'][0]
        ws = list(relative(parse(sop)))
        if mode == 'wireVSS' and len(ws) > 24:
            stats['over_limit'] += 1
            continue
        gold = enc.sentence(sop)
        before = enc.turn(prompt) + [enc.atom('role:' + reply['role'])]
        seq = before[-(vss.LIMIT-len(gold)+1):] + gold[:-1]
        x = torch.as_tensor(np.asarray(seq), device=vss.DEVICE, dtype=torch.float32)
        predicted = net(x[None])[0, -len(gold):]
        points = F.normalize(torch.as_tensor(np.asarray(gold), device=vss.DEVICE, dtype=torch.float32), dim=1)
        state = Prefix(enc) if mode == 'wireVSS' else None
        complete = True
        for i, point in enumerate(points):
            key = ws[i] if state else sop
            stats['positions'] += 1
            if key in index:
                stats['known'] += 1
                expected = index[key]
                if state:
                    opts = ranked(point, entries, vectors, state)
                    found = opts[0][0] if opts else None
                    if found != expected:
                        if not any(j == expected for j, _ in opts):
                            stats['missing_in_shortlist'] += 1
                        elif opts[0][1] and np.allclose(opts[0][1][0], gold[i], atol=1e-5):
                            stats['aliased'] += 1
                    alternatives = ranked(predicted[i], entries, vectors, state)
                    chosen = alternatives[0][0] if alternatives else None
                else:
                    found = int((vectors @ point).argmax())
                    chosen = int((vectors @ predicted[i]).argmax())
                    if found != expected and torch.allclose(vectors[found], vectors[expected], atol=1e-5):
                        stats['aliased'] += 1
                stats['gold_top1'] += found == expected
                stats['predicted_top1'] += chosen == expected
                complete &= found == expected
            else:
                complete = False
            if state:
                proposal = state.candidate(*key)
                if proposal is None or not np.array_equal(proposal[0], gold[i]):
                    raise ValueError('inconsistent prefix')
                state.append(*key, proposal)
        stats['all_gold_top1'] += complete
    return dict(dim=enc.dim, **stats)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--models', type=Path, required=True)
    args = ap.parse_args()
    pairs = sample()
    results = {}
    for mode in ['wireVSS', 'circuitVSS']:
        results[mode] = measure(args.models, mode, pairs)
        print(mode, results[mode], file=sys.stderr, flush=True)
    print(json.dumps(dict(seed=1, data=DATA, results=results), indent=2))
