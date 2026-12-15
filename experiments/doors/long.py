"""Post hoc, after the frozen runs were scored: does the load failure come from training on short contexts?

The frozen arms saw at most five statements and fell apart with eight more. Here the `door-word` arm is trained on
the same 4,000 sessions, each lengthened by zero to MOST statements about other training roles, and scored on the
test trials as they are and with eight statements added.

    python -m experiments.doors.long <seed>      writes runs-posthoc/long-s<seed>.json
"""
import hashlib
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

from wirevm.model import Model
from wirevm.tools import doors

from . import data
from .encoder import ENCODERS, DoorEncoder
from .run import DATA_SEED, TRAIN_SESSIONS, play, sessions

HERE = Path(__file__).resolve().parent
MOST = 12


def more(session, bank, rng, n):
    """n statements about roles other than the asked one, each at a place among the earlier turns."""
    fields = [f for f in bank.fields if f != session['field']]
    out = []
    for _ in range(n):
        key = (rng.choice(fields), rng.choice('01'))
        kind = rng.choice(data.SUPPORT) if rng.random() < 0.6 else rng.choice(data.OTHER)
        out.append((rng.randrange(len(session['earlier']) + 1), bank.facts[key][kind][0]))
    return out


def fit(seed):
    bank = data.Bank('support-train-v1')
    model = Model(dim=1024, hidden=128, names=doors.NAMES, seed=seed)
    model.enc = DoorEncoder(1024, **ENCODERS['door'])
    rng = random.Random(DATA_SEED + 2)
    examples, lengths = [], Counter()
    for s in sessions(bank, TRAIN_SESSIONS, DATA_SEED, 'word'):
        extra = more(s, bank, rng, rng.randrange(MOST + 1))
        lengths[len(s['earlier']) + len(extra)] += 1
        m, calls, _ = data.build(s, extra)
        examples.extend(e for e in model.examples(m, calls) if e[0].shape[0] > 1)
    model.fit(examples, epochs=10)
    return model, dict(decisions=len(examples), statements=dict(sorted(lengths.items())))


def loaded(session, bank, n):
    seed = int(hashlib.sha256(f"{session['id']}|{len(session['earlier'])}|{n}".encode()).hexdigest()[:12], 16)
    return more(session, bank, random.Random(seed), n)


def main():
    seed = int(sys.argv[1])
    t0 = time.time()
    model, info = fit(seed)
    bank = data.Bank('support-calibration-v1')
    result = dict(arm='door-word, lengthened training', seed=seed, most=MOST, training=info)
    for n in (0, 8):
        t = Counter()
        for full, absent in data.trials():
            a = play(model, full, loaded(full, bank, n))
            b = play(model, absent, loaded(absent, bank, n))
            term = 'alternate term' if full['renamed'] == '1' else 'original term'
            for group in ('all', term):
                t[group + ' | n'] += 1
                t[group + ' | pair passes'] += a == 'right' and b == 'right'
                t[group + ' | present: ' + a] += 1
                t[group + ' | removed: ' + ('stops' if b == 'right' else 'gives a statement' if b == 'wrong' else b)] += 1
        result[f'{n} more statements'] = dict(sorted(t.items()))
    t = Counter()
    for s in data.controls():
        t[s['kind'] + ' | n'] += 1
        t[s['kind'] + ' | ' + play(model, s)] += 1
    result['controls'] = dict(sorted(t.items()))
    result['seconds'] = round(time.time() - t0, 1)
    out = HERE / 'runs-posthoc'
    out.mkdir(exist_ok=True)
    (out / f'long-s{seed}.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'controls'}, indent=1))


if __name__ == '__main__':
    main()
