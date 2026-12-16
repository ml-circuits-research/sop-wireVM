#!/usr/bin/env python3
"""How the cost of one step grows with the number of TWires and of wires in working memory.

Synthetic working memory: n sentences, each with one number. Synthetic TWires: copies of tool.add under other
names (same contract, so each adds a full set of pairs to the menu). Reported: calls on the menu, and the time
to build and score it once (the model's cost per step; executing the chosen call is not included).

    python3 experiments/e1_toy/scaling.py [--out scaling.json]
"""
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from wirevm import VM, schema                                      # noqa: E402
from experiments.baseline_m0.policy_m0 import Featurizer, Policy                      # noqa: E402
from wirevm.twires import P, register                              # noqa: E402


def circuit(n):
    lines = []
    for i in range(n):
        lines += [f'@c{i} syntax.clause form=declarative verb="has" subject=$a{i} complement=$n{i}',
                  f'@a{i} syntax.nominal head="Ana"', f'@n{i} syntax.nominal dependent="{i + 2}" head="things"']
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    args = ap.parse_args()
    names = ['tool.add', 'tool.sub', 'tool.mul', 'tool.div']
    for k in range(4, 256):
        name = f'tool.x{k}'
        schema.add_text(f'@p.{k}.a tool.param twire="{name}" key="a" position=1 accepts=num\n'
                        f'@p.{k}.b tool.param twire="{name}" key="b" position=2 accepts=num')
        register(name, None, pure=lambda a, b: a + b, fp=lambda a, b: (a + b) % P, commutative=True)
        names.append(name)
    rows = []
    for tools in (4, 16, 64, 256):
        for wires in (5, 10, 20, 40):
            policy = Policy(Featurizer(ops=tuple(names[:tools]), kb=False))
            vm = VM()
            vm.load(circuit(wires))
            policy.f.featurize(vm)                     # warm the description cache, as in a real run
            t, reps = time.perf_counter(), 0
            while time.perf_counter() - t < 0.3:
                calls, M = policy.f.featurize(vm)
                policy.probabilities(M)
                reps += 1
            ms = 1000 * (time.perf_counter() - t) / reps
            rows.append({'twires': tools, 'number_wires': wires, 'calls': len(calls), 'ms_per_step': round(ms, 2)})
            print(rows[-1], flush=True)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump({'rows': rows, 'numpy': np.__version__}, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
