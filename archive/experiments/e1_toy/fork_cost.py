#!/usr/bin/env python3
"""What it costs to branch the machine (VM.fork, used by thinking and by discovery) as working memory grows.

fork copies the dictionaries of working memory; the wires themselves are shared, not copied (a wire is never
changed after it is made). Reported: microseconds per fork for working memories of growing size.

    python3 experiments/e1_toy/fork_cost.py [--out fork-cost.json]
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from wirevm import VM                                              # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    args = ap.parse_args()
    rows = []
    for n in (50, 500, 5000, 50000):
        vm = VM(capacity=10 ** 6)
        vm.load('\n'.join(f'@n{i} syntax.nominal dependent="{i}" head="things"' for i in range(n // 2)))
        t, reps = time.perf_counter(), 0
        while time.perf_counter() - t < 0.3:
            vm.fork()
            reps += 1
        rows.append({'wires': len(vm.wmem), 'microseconds_per_fork': round(1e6 * (time.perf_counter() - t) / reps, 1)})
        print(rows[-1], flush=True)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump({'rows': rows}, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
