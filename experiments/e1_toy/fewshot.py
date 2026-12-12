#!/usr/bin/env python3
"""E1b: how many examples of a new combination does the model need?

A family is taken out of training, then k of its problems are put back (k = 0, 2, 5, 10, 20). The model is
trained on reference traces and solves the unseen problems of that family alone, in closed loop.

    python3 experiments/e1_toy/fewshot.py [--seed 1] [--out fewshot-seed1.json]
"""
import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R                                                    # noqa: E402
from wirevm import toy                                             # noqa: E402

FAMILIES = ('sub_mul', 'add_div', 'two_mul_add', 'mul_sub', 'dozen_sub')
SHOTS = (0, 2, 5, 10, 20)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--out')
    args = ap.parse_args()
    rng = random.Random(args.seed)
    data = toy.dataset(1000, args.seed)
    train_set, test_set = data[:600], data[600:]
    items = [R.prepare(p, rng) for p in train_set]
    report = {'seed': args.seed, 'families': {}}
    for name in FAMILIES:
        own = [i for i in items if i['p']['family'] == name]
        rest = [i for i in items if i['p']['family'] != name]
        held = [p for p in test_set if p['family'] == name]
        row = {'unseen_problems': len(held), 'in_full_training': len(own), 'solved': {}}
        for k in SHOTS:
            kept = rest + own[:k]
            policy, _ = R.train(kept, [i['gold'] for i in kept], args.seed)
            right, _, _ = R.solved(policy, held)
            row['solved'][str(k)] = round(100 * right / max(len(held), 1), 1)
        report['families'][name] = row
        print(f"{name:12s} " + '  '.join(f"k={k}: {row['solved'][str(k)]:5.1f}%" for k in SHOTS), flush=True)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
