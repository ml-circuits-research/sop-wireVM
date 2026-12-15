"""Fit the door policy on the E72 training roles and score it on the frozen E72 test trials and controls.

    python -m experiments.doors.run dev  <arm> <seed>     fit, score the calibration roles only (no test data read)
    python -m experiments.doors.run test <arm> <seed>     fit, score everything, write runs/<arm>-s<seed>.json
    python -m experiments.doors.report                    collect runs/*.json into results.json and print the tables

Arms: ARMS below. Protocol: experiments/doors/protocol.md.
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

HERE = Path(__file__).resolve().parent
RUNS = HERE / 'runs'
TRAIN_SESSIONS, DEV_SESSIONS, LOAD = 4000, 600, 8
DATA_SEED = 7201
# arm: (encoder, the evidence a tie across two different role words needs to be the solution; see sessions())
ARMS = {
    'repo-word': ('repo', 'word'),
    'door-word': ('door', 'word'),
    'door-sense': ('door+senses', 'sense'),
    'door-label': ('door', 'label'),
}


def sessions(bank, n, seed, evidence='label'):
    """n sessions of a split. evidence says when a request that names the role by another word than the
    statements keeps its tie as the solution: 'label' always (the E72 labels), 'sense' when the two words share a
    WordNet noun sense, 'word' never. Otherwise its solution becomes the dead end: nothing the policy is given
    relates the two words."""
    rng, out = random.Random(seed), []
    while len(out) < n:
        s = data.sample(bank, rng)
        try:
            how = data.related(data.asked_word(s), s['field'])
        except LookupError:                 # a question whose reading holds no possessive nominal: one known case
            continue
        s['evidence'] = how or 'none'
        if s['tie'] is not None and how != 'same word' and (evidence == 'word' or evidence == 'sense' and not how):
            s = dict(s, tie=None, answer=False)
        out.append(s)
    return out


def fit(arm, seed):
    encoder, evidence = ARMS[arm]
    model = Model(dim=1024, hidden=128, names=doors.NAMES, seed=seed)
    model.enc = DoorEncoder(1024, **ENCODERS[encoder])
    train = sessions(data.Bank('support-train-v1'), TRAIN_SESSIONS, DATA_SEED, evidence)
    examples, menus = [], []
    for s in train:
        m, calls, _ = data.build(s)
        got = model.examples(m, calls)
        if got is None:
            raise RuntimeError(f'the solution is not on the menu: {s}')
        menus.append(got[0][0].shape[0])
        examples.extend(e for e in got if e[0].shape[0] > 1)        # a forced step teaches nothing
    model.fit(examples, epochs=10)
    info = dict(sessions=len(train), decisions=len(examples), mean_first_menu=round(sum(menus) / len(menus), 1),
                kinds=dict(Counter(s['kind'] for s in train)),
                solutions=dict(Counter('answer' if s['answer'] else 'tie, then the question' if s['tie'] is not None
                                       else 'the question' for s in train)))
    return model, info


def play(model, session, extra=()):
    """How a run ended, against the solution: right; open (it stopped at the question although a statement
    answers); wrong (it ended on a statement that is not the solution: another source, or an answer where none
    holds); none (it did not end)."""
    m, _, expected = data.build(session, extra)
    model.solve(m, max_steps=3)
    kind, wire = m.outcome()
    if kind == 'none':
        return 'none'
    if not session['answer']:
        return 'right' if kind == 'open' else 'wrong'
    return 'right' if wire == expected else 'open' if kind == 'open' else 'wrong'


def load(session, bank):
    """LOAD extra statements about calibration roles, at fixed pseudo-random places among the earlier turns."""
    seed = int(hashlib.sha256((session['id'] + '|' + str(len(session['earlier']))).encode()).hexdigest()[:12], 16)
    rng = random.Random(seed)
    extra = []
    for _ in range(LOAD):
        key = (rng.choice(bank.fields), rng.choice('01'))
        kind = rng.choice(data.SUPPORT) if rng.random() < 0.6 else rng.choice(data.OTHER)
        extra.append((rng.randrange(len(session['earlier']) + 1), bank.facts[key][kind][0]))
    return extra


def score_dev(model):
    bank = data.Bank('support-calibration-v1')
    tally = Counter()
    for s in sessions(bank, DEV_SESSIONS, DATA_SEED + 1):            # scored against the E72 labels in every arm
        how = play(model, s)
        groups = [s['kind']]
        if s['kind'] in ('answer', 'update'):
            groups.append(s['kind'] + ' | ' + s['evidence'])
        for group in groups:
            tally[group + ' | n'] += 1
            tally[group + ' | ' + how] += 1
    return dict(sorted(tally.items()))


def score_test(model):
    bank = data.Bank('support-calibration-v1')
    out = {}
    for name, loaded in (('primary', False), ('load', True)):
        t, swaps = Counter(), {}
        for full, absent in data.trials():
            a = play(model, full, load(full, bank) if loaded else ())
            b = play(model, absent, load(absent, bank) if loaded else ())
            ok = a == 'right' and b == 'right'
            term = 'alternate term' if full['renamed'] == '1' else 'original term'
            how = data.related(data.asked_word(full), full['field']) or 'no evidence'
            for group in ('all', term, 'evidence: ' + how, term + ' | pattern ' + full['pattern'],
                          term + (' | inverted' if full['inverted'] == '1' else ' | direct')):
                t[group + ' | n'] += 1
                t[group + ' | pair passes'] += ok
                t[group + ' | present: ' + a] += 1
                t[group + ' | removed: ' + ('stops' if b == 'right' else 'gives a value' if b == 'wrong' else b)] += 1
            swaps.setdefault((term, full['id'].rsplit('-', 1)[0]), []).append(a == 'right')
        for term in ('original term', 'alternate term'):
            groups = [v for (k, _), v in swaps.items() if k == term]
            t[term + ' | swap groups'] = len(groups)
            t[term + ' | both swaps right with the source present'] = sum(all(v) for v in groups)
        out[name] = dict(sorted(t.items()))
    t = Counter()
    for s in data.controls():
        t[s['kind'] + ' | n'] += 1
        t[s['kind'] + ' | ' + play(model, s)] += 1
    out['controls'] = dict(sorted(t.items()))
    return out


def main():
    mode, arm, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    t0 = time.time()
    model, info = fit(arm, seed)
    result = dict(arm=arm, seed=seed, encoder=ARMS[arm][0], evidence=ARMS[arm][1], training=info,
                  calibration_roles=score_dev(model))
    if mode == 'test':
        result.update(score_test(model))
    result['seconds'] = round(time.time() - t0, 1)
    if mode == 'test':
        RUNS.mkdir(exist_ok=True)
        (RUNS / f'{arm}-s{seed}.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k in ('arm', 'seed', 'training', 'calibration_roles', 'seconds')}, indent=1))


if __name__ == '__main__':
    main()
