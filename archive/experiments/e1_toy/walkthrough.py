#!/usr/bin/env python3
"""Training and solving, shown on real data: what goes in, what comes out, at every stage.
The pages docs/specs/DS/DS12-training.md and 13-solving.md quote this script's output.

    python3 experiments/e1_toy/walkthrough.py [--seed 1]
"""
import argparse
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R                                                    # noqa: E402
from wirevm import search, toy                                     # noqa: E402


def words(f, toks):
    back = {v: k for k, v in f.vocab.items()}
    return [back.get(t, '?') for t in toks if t > 0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    data = toy.dataset(1000, args.seed)
    train, test = data[:600], data[600:]

    print('=== 1. One training problem, as the system receives it')
    p = next(q for q in train if q['family'] == 'mul_sub' and len(q['numbers']) == 3)
    print('text:    ', p['text'])
    print('answer:  ', p['answer'])
    print('steps:   ', search.ordered_steps(R.prepare(p, random.Random(0))['gold'],
                                            [float(x) for x in p['numbers']]))
    print('circuit (from the reader):')
    print('   ' + p['sop'].replace('\n', '\n   '))

    print('\n=== 2. Discovery: the trace that reaches the answer, replayed on the machine')
    item = R.prepare(p, rng)
    expr = search.by_steps(item['leaves'], item['steps'], rng, twins=item['twins'][:1])
    calls = search.compile_trace(expr, item['leaves'], item['order'])
    vm = R.machine(p)
    search.replay(vm, calls)
    for c in vm.trace:
        print('  ', c)
    print('   halted with', vm.answer, '| expected', p['answer'])

    print('\n=== 3. The training examples this one problem gives: one per step')
    f = R.Featurizer(ops=R.CORE)
    examples = R.examples_of(item, expr, f)
    for n, (M, gold) in enumerate(examples):
        print(f'   step {n + 1}: {M.shape[0]} valid calls, each described by up to {M.shape[1]} feature numbers; '
              f'the call taken is number {gold} in the list')

    print('\n=== 4. How one call is described: the facts behind its feature numbers (step 1)')
    vm = R.machine(p)
    cands, M = f.featurize(vm)
    st = f.static(vm)
    bound = {}
    search.replay(R.machine(p), calls[:1], lambda m, n, prm: bound.update(prm))
    for key, wire in bound.items():
        d = f.describe(vm, vm.wmem[wire], st)
        print(f'   {key} = ${wire} ({vm.wmem[wire].get("value")}): context {words(f, d[0])}')
    print('   the question:', words(f, st['q']))

    print('\n=== 5. Training on all 600 problems')
    items = [R.prepare(q, rng) for q in train]
    policy, n = R.train(items, [i['gold'] for i in items], args.seed)
    print(f'   examples: {n}; weights: {policy.w.size}; weights that are not zero: {int((policy.w != 0).sum())}')
    policy.save('/tmp/walkthrough-model.npz')
    print(f"   model file: {os.path.getsize('/tmp/walkthrough-model.npz')} bytes, {len(policy.f.vocab)} words in the vocabulary")

    print('\n=== 6. Solving an unseen problem: the model asked at every step')
    q = next(x for x in test if x['family'] == 'mul_sub' and len(x['numbers']) == 3)
    print('text:', q['text'])
    vm = R.machine(q)
    while not vm.halted:
        cands, M = policy.f.featurize(vm)
        scores = policy.w[M].sum(axis=1)
        prob = policy.probabilities(M)
        order = np.argsort(-scores)
        print(f'   {len(cands)} valid calls; best three:')
        for k in order[:3]:
            nm, prm = cands[k]
            print(f'      score {scores[k]:7.2f}  probability {prob[k] * 100:5.1f}%  {nm} ' +
                  ' '.join(f'{a}=${b}' for a, b in prm.items()))
        nm, prm = cands[order[0]]
        made = vm.step(vm.call(nm, **prm))
        print('      executed:', vm.trace[-1], *(['->', str(vm.wmem[made[0]])] if made else []))
    print('   answer:', vm.answer, '| expected', q['answer'])


if __name__ == '__main__':
    main()
