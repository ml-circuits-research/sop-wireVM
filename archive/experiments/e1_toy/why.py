#!/usr/bin/env python3
"""Why the model chose this call and not that one: the score of two candidates, fact by fact, and, for the
facts that decided, how often they occurred in training on calls that were taken and on calls that were not.

    python3 experiments/e1_toy/why.py [--seed 1] [--step 1]
"""
import argparse
import collections
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R                                                    # noqa: E402
from wirevm import toy                                             # noqa: E402
from experiments.baseline_m0.policy_m0 import Featurizer, Policy                      # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--step', type=int, default=1)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    data = toy.dataset(1000, args.seed)
    items = [R.prepare(p, rng) for p in data[:600]]
    policy = Policy(Featurizer(ops=R.CORE), args.seed)
    examples = []
    for i in items:
        examples += R.examples_of(i, i['gold'], policy.f) or []
    policy.fit(examples)

    # how often each feature index was on the taken call, and on calls not taken
    taken, not_taken = collections.Counter(), collections.Counter()
    for M, gold in examples:
        for r in range(M.shape[0]):
            for index in set(M[r].tolist()):
                (taken if r == gold else not_taken)[index] += 1

    p = next(x for x in data[600:] if x['family'] == 'mul_sub' and len(x['numbers']) == 3)
    vm = R.machine(p)
    for _ in range(args.step - 1):
        vm.step(policy.choose(vm))
    calls, M = policy.f.featurize(vm)
    scores = policy.w[M].sum(axis=1)
    first, second = np.argsort(-scores)[:2]
    print(p['text'])
    print(f'step {args.step}: {len(calls)} calls on the menu, {len(examples)} training examples\n')
    facts = {}
    for k in (first, second):
        name, params = calls[k]
        facts[k] = policy.explain(vm, name, params)
        print(f'{name} ' + ' '.join(f'{a}=${b}' for a, b in params.items()) +
              f'   score {scores[k]:.2f} = sum of {len(facts[k])} weights')
    print('\nfacts that differ between the two, by how much they move the score:')
    a = {label: (i, w) for label, i, w in facts[first]}
    b = {label: (i, w) for label, i, w in facts[second]}
    rows = [(w, label, i, 'first only') for label, (i, w) in a.items() if label not in b]
    rows += [(-w, label, i, 'second only') for label, (i, w) in b.items() if label not in a]
    rows.sort(key=lambda r: -abs(r[0]))
    print(f'   {"weight":>7}  {"on":11}  {"in training: taken / not taken":31}  fact')
    for w, label, i, side in rows[:14]:
        sign = w if side == 'first only' else -w
        print(f'   {sign:7.2f}  {side:11}  {taken[i]:>8} / {not_taken[i]:<20}  {label}')
    common = sum(w for label, (i, w) in a.items() if label in b)
    print(f'\n   the facts both calls share add {common:.2f} to each; the difference '
          f'{scores[first] - scores[second]:.2f} comes from the facts above')


if __name__ == '__main__':
    main()
