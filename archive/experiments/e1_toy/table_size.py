#!/usr/bin/env python3
"""How large must the weight table be? The same reference traces, tables of 2^b weights.

Reported per size: weights that are not zero after training (the facts in use, minus those that share an
index), and unseen problems solved.

    python3 experiments/e1_toy/table_size.py [--seed 1] [--out table-size-seed1.json]
"""
import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R                                                    # noqa: E402
from wirevm import toy                                             # noqa: E402
from experiments.baseline_m0.policy_m0 import Featurizer, Policy                      # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--out')
    args = ap.parse_args()
    rng = random.Random(args.seed)
    data = toy.dataset(1000, args.seed)
    items = [R.prepare(p, rng) for p in data[:600]]
    report = {'seed': args.seed, 'sizes': {}}
    for bits in (8, 10, 12, 14, 16, 18, 22):
        policy = Policy(Featurizer(bits=bits, ops=R.CORE), args.seed)
        examples = []
        for i in items:
            examples += R.examples_of(i, i['gold'], policy.f) or []
        policy.fit(examples)
        right, _, _ = R.solved(policy, data[600:])
        row = {'weights': 1 << bits, 'not_zero': int((policy.w != 0).sum()), 'unseen_solved': round(100 * right / 400, 1)}
        report['sizes'][str(bits)] = row
        print(bits, row, flush=True)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
