"""Counterfactual noise test with known prefix, independent of Transformer weights."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from composition import compare
from recovery import sample
from refs import relative
from wirevm import literals, reading
from wirevm.compose import Compose
from wirevm.fields import Fields
from wirevm.decode_vsa import Prefix
from wirevm.sop import parse


def probe(pairs, dim, schema, values):
    enc = Fields('wireVSS', dim, schema)
    decoder = Compose(enc, None, values)
    rng = np.random.default_rng(1)
    counts = {c: Counter() for c in (1., .9, .7, .5)}
    for prompt, reply in pairs:
        decoder.context(v for sop in prompt['circuits'] for v in literals.literals(sop))
        sop = reply['circuits'][0]
        state = Prefix(enc)
        for entry, point in zip(relative(parse(sop)), enc.sentence(sop), strict=True):
            keys = [k for k, _, _ in entry[1]]
            if len(set(keys)) < len(keys):
                noise = rng.standard_normal(dim).astype(np.float32)
                noise -= point * (noise @ point / (point @ point))
                noise = enc.unit(noise)
                for c, counter in counts.items():
                    q = c * point + np.float32(np.sqrt(1-c*c)) * noise
                    if not np.isclose((q @ point) / dim, c, atol=1e-5):
                        raise ValueError('wrong noise level')
                    hit = decoder.wire(q, state)
                    compare(counter, entry, hit[0] if hit else None, False, decoder)
            state.append(*entry, state.candidate(*entry))
    return {str(c): {k: v for k, v in counter.items() if k.startswith('repeat')} for c, counter in counts.items()}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--models', type=Path, required=True)
    args = ap.parse_args()
    values = literals.load(args.models / 'literals.zip')
    schema = reading.declared_schema()
    pairs = sample()
    print(json.dumps(dict(seed=1, by_dim_cosine={str(d): probe(pairs, d, schema, values)
                                                 for d in [512, 1024, 2048, 4096]}), indent=2))
