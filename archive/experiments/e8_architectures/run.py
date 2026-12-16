#!/usr/bin/env python3
"""E8: three architectures on one shared dataset, with no rule written by hand.

    Search   the model chooses the next call; on a fork of the machine the few likeliest calls are tried, runs
             that reach an answer vote with their probabilities (wirevm/think.py, no check registered): it can
             go back and try another call
    Step     the same model chooses the next call and the machine executes it; never goes back
    Plan     a model of the same size decides every call from the problem as read, before any result is seen;
             the machine executes the plan (the list of legal calls still changes as results appear)

Search and Step use the same trained model: the only difference between them is going back. Step and Plan
differ only in what the model looks at: the current state, or the initial state and the step number.

Data: datasets/mix-v1 (wirevm/datasets.py): five kinds of task, fixed splits; every label a sequence of
calls verified by running it. All three architectures train on the `train` rows only.

    SOPWORLD_ROOT=../soplang-words-lib python3 experiments/e8_architectures/run.py --seed 1 --out results-seed1.json
"""
import argparse
import json
import os
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
from wirevm import datasets as D, search, think                  # noqa: E402
from wirevm.model import Model                                    # noqa: E402


def examples(model, rows):
    out, missing = [], 0
    for r in rows:
        got = model.examples(D.machine(r), D.from_json(r['calls']))
        if got is None:
            missing += 1
        else:
            out += got
    return out, missing


def answer(arch, model, row):
    vm = D.machine(row)
    if arch == 'Search':
        return think.think(model, vm).answer
    return model.solve(vm)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', default='mix-v1')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--epochs', type=int, default=10)
    ap.add_argument('--out')
    args = ap.parse_args()
    t0 = time.time()
    D.tools()
    rows = D.load(args.dataset)
    names = sorted({c[0] for r in rows for c in r['calls']})
    train = [r for r in rows if r['split'] == 'train']
    test = [r for r in rows if r['split'] != 'train']
    report = {'dataset': args.dataset, 'seed': args.seed, 'train_rows': len(train), 'menu': names, 'models': {}}
    models = {}
    for kind, plan in (('step', False), ('plan', True)):
        m = Model(names=names, plan=plan, seed=args.seed)
        ex, missing = examples(m, train)
        t = time.time()
        m.fit(ex, epochs=args.epochs)
        report['models'][kind] = {'training_steps': len(ex), 'rows_not_offered': missing, 'seconds': round(time.time() - t)}
        models[kind] = m
        del ex
        print(f"{kind} model: {report['models'][kind]['training_steps']} steps, {report['models'][kind]['seconds']} s", flush=True)
    use = {'Search': models['step'], 'Step': models['step'], 'Plan': models['plan']}
    cells = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    ms = defaultdict(float)
    for r in test:
        for arch, model in use.items():
            t = time.time()
            got = answer(arch, model, r)
            ms[arch] += time.time() - t
            c = cells[f"{r['kind']} / {r['split']}"][arch]
            c[0] += search.same_answer(got, r['answer'])
            c[1] += 1
    report['solved'] = {cell: {arch: round(100 * a / b, 1) for arch, (a, b) in v.items()} | {'rows': next(iter(v.values()))[1]}
                        for cell, v in sorted(cells.items())}
    report['ms_per_problem'] = {arch: round(1000 * t / len(test), 1) for arch, t in ms.items()}
    report['seconds'] = round(time.time() - t0)
    for cell, v in report['solved'].items():
        print(f'{cell:34s} ' + '  '.join(f'{k} {x}' for k, x in v.items()), flush=True)
    print(report['ms_per_problem'], report['seconds'], 's')
    if args.out:
        with open(args.out, 'w') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
