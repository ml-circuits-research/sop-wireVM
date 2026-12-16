#!/usr/bin/env python3
"""E4: a rule engine behind one TWire, learned in the loop.

The micro-world gets a second kind of problem, family relations ("Ana is the mother of Dan. Dan is the father
of Mia. Who is the grandparent of Mia?"). Nothing about families is in the model or in the machine: the rules
are SOP Lang wires (worlds/kin/rules.sop) run by sopworld behind the TWire tool.deduce. The rules read the
syntax wires themselves, so the same engine call translates the sentences into facts and reasons over them.

Trained on the 13 arithmetic families and on grandparent questions only. Tested on unseen problems of all of
these, and on two kinds of question never seen in training, sibling and uncle, which need other rules of the
engine (uncle chains two of them).

With --text-order, discovery tries the nominals in text order instead of from the question back. The traces
it finds are equally right but start from different wires in different problems; the run shows what that
costs the model and how much of it thinking wins back.

    python3 experiments/e4_engine/run.py --sopworld ../soplang-words-lib [--seed 1] [--text-order] [--out results.json]
"""
import argparse
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(HERE, '..', 'e1_toy'))
import run as R                                                    # noqa: E402
from wirevm import search, think, toy                              # noqa: E402
from wirevm.tools.engine import SopworldEngine, register_engine  # noqa: E402
from experiments.baseline_m0.policy_m0 import Featurizer, Policy                      # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sopworld', required=True, help='a checkout of soplang-words-lib')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--text-order', action='store_true', help='discovery tries nominals in text order, not from the question back')
    ap.add_argument('--out')
    args = ap.parse_args()
    engine = SopworldEngine(args.sopworld, os.path.join(ROOT, 'worlds/kin/rules.sop'), [os.path.join(ROOT, 'worlds/kin/words.sop'), os.path.join(ROOT, 'experiments/e4_engine/reading.sop')])
    register_engine('tool.deduce', engine)
    rng = random.Random(args.seed)
    t0 = time.time()
    train_set = toy.dataset(700, args.seed, toy.FAMILIES + ['kin_grand'])
    test_set = toy.dataset(600, args.seed + 1000, toy.FAMILIES + toy.LOGIC)
    seen = {p['text'] for p in train_set}
    test_set = [p for p in test_set if p['text'] not in seen]

    policy = Policy(Featurizer(extra=('tool.deduce',), facts=True), args.seed)
    examples, found, kin = [], 0, 0
    for p in train_set:
        if p['family'] in toy.LOGIC:                      # discovery through the engine: try, and check the answer
            kin += 1
            calls = search.find_calls(R.machine(p), p['answer'], ['tool.deduce'], 2, from_question=not args.text_order)
            if calls is None:
                continue
            found += 1
            vm = R.machine(p)
            for name, params in calls:
                cands, M = policy.f.featurize(vm)
                examples.append((M, cands.index((name, params))))
                vm.step(vm.call(name, **params))
        else:
            item = R.prepare(p, rng)
            examples += R.examples_of(item, item['gold'], policy.f) or []
    policy.fit(examples)
    t_train = time.time() - t0

    rows = {}
    for p in test_set:
        got = policy.solve(R.machine(p))
        slow = think.think(policy, R.machine(p))
        row = rows.setdefault(p['family'], [0, 0, 0])
        row[0] += 1
        row[1] += search.same_answer(got, p['answer'])
        row[2] += search.same_answer(slow.answer, p['answer'])
    arithmetic = [v for k, v in rows.items() if k not in toy.LOGIC]
    report = {
        'seed': args.seed, 'discovery_order': 'text' if args.text_order else 'from the question', 'train': len(train_set), 'test': len(test_set), 'training_steps': len(examples),
        'kin_training_problems': kin, 'kin_traces_found': found,
        'unseen_solved': {
            'arithmetic, 13 families': {'problems': sum(v[0] for v in arithmetic),
                                        'first_choice': round(100 * sum(v[1] for v in arithmetic) / sum(v[0] for v in arithmetic), 1),
                                        'thinking': round(100 * sum(v[2] for v in arithmetic) / sum(v[0] for v in arithmetic), 1)},
            **{k: {'problems': rows[k][0], 'first_choice': round(100 * rows[k][1] / rows[k][0], 1),
                   'thinking': round(100 * rows[k][2] / rows[k][0], 1)} for k in toy.LOGIC if k in rows},
        },
        'engine_calls': engine.calls, 'seconds': round(time.time() - t0, 1), 'training_seconds': round(t_train, 1),
    }
    # one run in full, with the proof the engine gave
    p = next(q for q in test_set if q['family'] == 'kin_uncle')
    vm = R.machine(p)
    policy.solve(vm)
    report['example'] = {'text': p['text'], 'expected': p['answer'], 'answer': vm.answer,
                         'trace': [str(c) for c in vm.trace],
                         'proof': vm.proof.get(vm.answer_wire) if vm.answer_wire else None}
    print(json.dumps(report, indent=2))
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')
    engine.close()


if __name__ == '__main__':
    main()
