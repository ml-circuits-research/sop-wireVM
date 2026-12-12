#!/usr/bin/env python3
"""How the model chooses a call and its parameters: one unseen problem, step by step.

Trains the baseline on reference traces (as E1 does), takes the first unseen problem of the family mul_sub
that has no unrelated sentence, and prints at every step how many calls the machine would accept and the
three the model finds most likely.

    python3 experiments/e1_toy/show_choice.py [--seed 1]
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R                                                    # noqa: E402
from wirevm import toy                                             # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    data = toy.dataset(1000, args.seed)
    items = [R.prepare(p, rng) for p in data[:600]]
    policy, _ = R.train(items, [i['gold'] for i in items], args.seed)
    p = next(q for q in data[600:] if q['family'] == 'mul_sub' and len(q['numbers']) == 3)
    print(p['text'], '  expected:', p['answer'])
    vm = R.machine(p)
    for w in vm.numbers():
        print('  ', w)
    step = 0
    while not vm.halted and step < 8:
        step += 1
        calls, M = policy.f.featurize(vm)
        pr = policy.probabilities(M)
        kinds = {}
        for name, _ in calls:
            kinds[name] = kinds.get(name, 0) + 1
        print(f'step {step}: {len(calls)} valid calls {kinds}')
        order = pr.argsort()[::-1]
        for k in order[:3]:
            name, params = calls[k]
            print(f'    {pr[k] * 100:5.1f}%  {name} ' + ' '.join(f'{a}=${b}' for a, b in params.items()))
        name, params = calls[order[0]]
        for i in vm.step(vm.call(name, **params)):
            print('      ->', vm.wmem[i])
    print('answer:', vm.answer)


if __name__ == '__main__':
    main()
