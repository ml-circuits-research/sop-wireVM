#!/usr/bin/env python3
"""E5: thinking. When the first choice is not enough: try variants, check them, decide, keep what held.

Part A, thinking against the first choice. Models of different quality (trained on traces discovered from
the answer only, from one twin, from intermediate values, from steps, and on reference traces) solve the
same unseen problems twice: by their first choice at every step, and by thinking (wirevm/think.py): a beam
of variants, checks that need no answer key, a vote. Reported: problems solved, and, when the system may
abstain below a support threshold, how many it answers and how many of those are right.

Part B, consolidation. A family of problems is new: two solved examples, and a pool of its problems WITHOUT
answers. The system thinks about the pool, keeps the decisions with enough support as training examples,
and is trained again; twice. Reported: the first-choice accuracy on unseen problems of the family before
and after, and how many of the kept decisions were right (known to the experiment, not to the system).

    python3 experiments/e5_think/run.py [--seed 1] [--out results.json]
"""
import argparse
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'e1_toy'))
import run as R                                                    # noqa: E402
from wirevm import search, think, toy                              # noqa: E402
from experiments.baseline_m0.policy_m0 import Featurizer, Policy                      # noqa: E402
from experiments.baseline_m0 import checks_m0                                       # noqa: E402
from wirevm.twires import TWIRES                                   # noqa: E402


def choose(items, how, rng):
    out = []
    for i in items:
        if how == 'reference':
            out.append(i['gold'])
        elif how == 'answer':
            h = search.select(i['hits'], i['leaves'], 'answer', rng)
            out.append(h[2] if h else None)
        elif how == 'twin':
            h = search.select(i['hits'], i['leaves'], 'twin', rng, twins=i['twins'][:1])
            out.append(h[2] if h else None)
        elif how == 'waypoints':
            out.append(search.by_waypoints(i['leaves'], [TWIRES[n].pure(a, b) for n, a, b in i['steps']], rng,
                                           search.computing(R.CORE)))
        elif how == 'steps':
            out.append(search.by_steps(i['leaves'], i['steps'], rng))
    return out


def compare(policy, problems, thresholds=(0.5, 0.8)):
    first = slow = runs = 0
    gates = {t: [0, 0] for t in thresholds}
    t_first = t_slow = 0.0
    for p in problems:
        t = time.perf_counter()
        got = policy.solve(R.machine(p))
        t_first += time.perf_counter() - t
        t = time.perf_counter()
        d = think.think(policy, R.machine(p))
        t_slow += time.perf_counter() - t
        first += search.same_answer(got, p['answer'])
        slow += search.same_answer(d.answer, p['answer'])
        runs += len(d.runs)
        for th in thresholds:
            if d.answer is not None and d.support >= th:
                gates[th][0] += 1
                gates[th][1] += search.same_answer(d.answer, p['answer'])
    n = len(problems)
    return {'first_choice': round(100 * first / n, 1), 'thinking': round(100 * slow / n, 1),
            'thinking_with_abstention': {str(th): {'answered': round(100 * a / n, 1), 'right_among_answered': round(100 * r / max(a, 1), 1)}
                                         for th, (a, r) in gates.items()},
            'finished_runs_per_problem': round(runs / n, 1),
            'ms_per_problem': {'first_choice': round(1000 * t_first / n, 1), 'thinking': round(1000 * t_slow / n, 1)}}


def main():
    checks_m0.register()                       # E5 measured thinking with the hand-written checks of that time
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--out')
    args = ap.parse_args()
    rng = random.Random(args.seed)
    t0 = time.time()
    data = toy.dataset(1000, args.seed)
    train_set, test_set = data[:600], data[600:]
    items = [R.prepare(p, rng) for p in train_set]
    report = {'seed': args.seed, 'train': len(items), 'test': len(test_set), 'thinking_against_first_choice': {}, 'consolidation': {}}

    for how in ('answer', 'twin', 'waypoints', 'steps', 'reference'):
        policy, _ = R.train(items, choose(items, how, rng), args.seed)
        row = report['thinking_against_first_choice'][how] = compare(policy, test_set)
        print(f"{how:10s} first choice {row['first_choice']:5.1f}%   thinking {row['thinking']:5.1f}%   "
              f"support>=0.8: answers {row['thinking_with_abstention']['0.8']['answered']:5.1f}%, right {row['thinking_with_abstention']['0.8']['right_among_answered']:5.1f}%", flush=True)

    for name in ('sub_mul', 'add_div', 'two_mul_add'):
        own = [i for i in items if i['p']['family'] == name]
        labelled, pool = own[:2], [i['p'] for i in own[2:]]
        base = [i for i in items if i['p']['family'] != name] + labelled
        held = [p for p in test_set if p['family'] == name]
        policy = Policy(Featurizer(ops=R.CORE), args.seed)
        base_examples = []
        for i in base:
            base_examples += R.examples_of(i, i['gold'], policy.f) or []
        policy.fit(base_examples)
        before = compare(policy, held)
        row = {'unseen_problems': len(held), 'pool_without_answers': len(pool),
               'before': {'first_choice': before['first_choice'], 'thinking': before['thinking']}, 'rounds': []}
        for _ in range(2):
            kept = right = 0
            fresh = Policy(Featurizer(ops=R.CORE), args.seed)
            examples = []
            for i in base:
                examples += R.examples_of(i, i['gold'], fresh.f) or []
            for p in pool:
                d = think.think(policy, R.machine(p))
                if d.answer is None or d.support < 0.5:
                    continue
                got = think.consolidate(d, lambda p=p: R.machine(p), fresh)
                if got:
                    kept += 1
                    right += search.same_answer(d.answer, p['answer'])
                    examples += got
            fresh.fit(examples)
            policy = fresh
            after = compare(policy, held)
            row['rounds'].append({'kept': kept, 'kept_right': right, 'first_choice': after['first_choice'], 'thinking': after['thinking']})
        report['consolidation'][name] = row
        print(f"{name:12s} before: first {row['before']['first_choice']:5.1f}% think {row['before']['thinking']:5.1f}%   " +
              '   '.join(f"round {n + 1}: kept {r['kept']} ({r['kept_right']} right), first {r['first_choice']:5.1f}%" for n, r in enumerate(row['rounds'])), flush=True)

    report['seconds'] = round(time.time() - t0, 1)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
