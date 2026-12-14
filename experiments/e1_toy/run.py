#!/usr/bin/env python3
"""E1: the self-learning loop, end to end, on the micro-world of wirevm/toy.py.

For every training problem the machine is given the circuit of the text and one of five kinds of solution:

  answer      the final answer only                         -> the cheapest trace that reaches it
  refine      the answer only, then three rounds in which the model trained so far picks, among the traces
              that reach the answer, the one it finds most likely, and is trained again
  twin        the answer, and the answer of the same problem with other numbers (anti-shortcut)
  twins x3    the same with three such twin problems
  waypoints   the intermediate values of a worked solution
  steps       the steps of a worked solution (operation and operand values)
  steps+twin  the steps, and the twin's answer to settle which of two equal numbers a step means

and, as the upper bound, `reference`: the program the generator used. Traces are discovered (wirevm/search.py),
the next-TWire model is trained on them (M0, experiments/baseline_m0/policy_m0.py), and the model then solves unseen problems of the
same families by itself: it picks a call, the machine executes it, until tool.halt.

Reported: how many discovered traces are the reference function, and how many unseen problems are solved.
Two more measurements use the reference traces: a family of problems left out of training (does the model
compose steps it never saw together?), and circuits damaged the way a reader errs (a lost attachment, a
wrong one, a lost word).

    python3 experiments/e1_toy/run.py [--train 600] [--test 400] [--seed 1] [--out results.json]
"""
import argparse
import json
import os
import random
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from wirevm import VM, search, toy                                # noqa: E402
from wirevm.sop import parse as search_parse                      # noqa: E402
from wirevm.kb import MemoryKB                                    # noqa: E402
from experiments.baseline_m0.policy_m0 import Featurizer, Policy                     # noqa: E402

CORE = ('tool.add', 'tool.sub', 'tool.mul', 'tool.div')
KB_WIRES = {'dozen': 'k.dozen', 'week': 'k.week', 'pair': 'k.pair'}
KB = MemoryKB(toy.KB)


def machine(p):
    vm = VM(kb=KB)
    vm.load(p.get('damaged') or p['sop'])
    return vm


def damage(sop, rate, rng):
    """Reader errors, one per sentence at most, each sentence with probability `rate`: a clause loses a
    complement or a subject, a relation starts at the wrong wire, or subject and complement are exchanged.
    No word is lost: the reader's alignment check keeps every word of the text in a valid circuit, so its
    errors are errors of structure."""
    wires = search_parse(sop)
    clauses = [w for w in wires if w.type == 'syntax.clause']
    for c in clauses:
        if rng.random() >= rate:
            continue
        kind = rng.choice(['detach', 'reattach', 'swap'])
        if kind == 'detach':
            keys = [n for n, (k, _, _) in enumerate(c.slots) if k in ('complement', 'subject')]
            if keys:
                del c.slots[rng.choice(keys)]
        elif kind == 'reattach':
            rels = [w for w in wires if w.type == 'syntax.relation' and w.get('from') == c.id]
            if rels:
                r = rng.choice(rels)
                other = rng.choice([w.id for w in wires if w.type == 'syntax.nominal'])
                r.slots = [(k, kind_, other if k == 'from' else v) for k, kind_, v in r.slots]
        else:
            flip = {'subject': 'complement', 'complement': 'subject'}
            c.slots = [(flip.get(k, k), kind_, v) for k, kind_, v in c.slots]
    return wires


def prepare(p, rng):
    """Everything discovery needs for one problem."""
    vm = machine(p)
    leaves = search.leaves_of(vm, rng)
    gold = search.gold_expression(p['program'], leaves, KB_WIRES)
    values = [v for _, v, _, _ in leaves]
    twins = []
    for twin in p['twins']:
        q = iter(twin['numbers'])
        twins.append(([float(next(q)) if wire.startswith('q') else v for wire, v, _, _ in leaves], twin['answer']))
    return {'p': p, 'leaves': leaves, 'gold': gold, 'gold_fp': search.fingerprint(gold, leaves),
            'order': {i: n for n, i in enumerate(vm.wmem)}, 'values': values,
            'hits': search.discover(leaves, p['answer'], 3, search.computing(CORE)),
            'twins': twins, 'steps': search.ordered_steps(gold, values)}


def examples_of(item, expr, featurizer):
    """Replay a trace and collect (feature matrix, index of the executed call) at every step."""
    out = []

    def on_step(vm, name, params):
        calls, M = featurizer.featurize(vm)
        out.append((M, calls.index((name, params))))
    try:
        search.replay(machine(item['p']), search.compile_trace(expr, item['leaves'], item['order']), on_step)
    except ValueError:                                   # the call is not among the candidates
        return None
    return out


def likelihood(item, expr, policy):
    total = [0.0]

    def on_step(vm, name, params):
        calls, M = policy.f.featurize(vm)
        total[0] += float(np.log(policy.probabilities(M)[calls.index((name, params))] + 1e-12))
    try:
        search.replay(machine(item['p']), search.compile_trace(expr, item['leaves'], item['order']), on_step)
    except ValueError:
        return -1e9
    return total[0]


def train(items, chosen, seed):
    policy = Policy(Featurizer(ops=CORE), seed)
    examples = []
    for item, expr in zip(items, chosen):
        if expr is not None:
            examples += examples_of(item, expr, policy.f) or []
    policy.fit(examples)
    return policy, len(examples)


def solved(policy, problems, abstain_below=0.0):
    right = answered = 0
    by_family = {}
    for p in problems:
        got = policy.solve(machine(p), abstain_below=abstain_below)
        ok = got is not None and search.close(got, p['answer'])
        answered += got is not None
        right += ok
        f = by_family.setdefault(p['family'], [0, 0])
        f[0] += ok
        f[1] += 1
    return right, answered, {k: round(100 * a / b, 1) for k, (a, b) in sorted(by_family.items())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--train', type=int, default=600)
    ap.add_argument('--test', type=int, default=400)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--out')
    args = ap.parse_args()
    rng = random.Random(args.seed)
    t0 = time.time()
    data = toy.dataset(args.train + args.test, args.seed)
    train_set, test_set = data[:args.train], data[args.train:]
    test_texts = {p['text'] for p in test_set}
    train_set = [p for p in train_set if p['text'] not in test_texts]
    items = [prepare(p, rng) for p in train_set]
    t_search = time.time() - t0
    hits = [len(i['hits']) for i in items]
    report = {'train': len(items), 'test': len(test_set), 'seed': args.seed,
              'discovery_seconds': round(t_search, 1),
              'traces_reaching_the_answer': {'median': float(np.median(hits)), 'mean': round(float(np.mean(hits)), 1),
                                             'problems_with_more_than_one': round(100 * float(np.mean([h > 1 for h in hits])), 1)},
              'strategies': {}}

    def pick(how):
        out = []
        for i in items:
            if how == 'reference':
                out.append(i['gold'])
            elif how in ('answer', 'twin', 'twins x3'):
                h = search.select(i['hits'], i['leaves'], how[:4].rstrip('s') if how != 'answer' else how, rng,
                                  twins=i['twins'][:1] if how == 'twin' else i['twins'])
                out.append(h[2] if h else None)
            elif how == 'waypoints':
                out.append(search.by_waypoints(i['leaves'], [search.TWIRES[n].pure(a, b) for n, a, b in i['steps']], rng,
                                               search.computing(CORE)))
            elif how == 'steps':
                out.append(search.by_steps(i['leaves'], i['steps'], rng))
            elif how == 'steps+twin':
                out.append(search.by_steps(i['leaves'], i['steps'], rng, twins=i['twins'][:1]))
        return out

    def record(name, chosen, policy, n_examples):
        exact = [e is not None and search.fingerprint(e, i['leaves']) == i['gold_fp'] for i, e in zip(items, chosen)]
        right, answered, fam = solved(policy, test_set)
        r2, a2, _ = solved(policy, test_set, abstain_below=0.5)
        report['strategies'][name] = {
            'traces_found': round(100 * float(np.mean([e is not None for e in chosen])), 1),
            'traces_that_are_the_reference': round(100 * float(np.mean(exact)), 1),
            'training_steps': n_examples,
            'unseen_problems_solved': round(100 * right / len(test_set), 1),
            'with_abstention_below_0.5': {'answered': round(100 * a2 / len(test_set), 1),
                                          'right_among_answered': round(100 * r2 / max(a2, 1), 1)},
            'by_family': fam,
        }
        print(f"{name:11s} traces = reference {report['strategies'][name]['traces_that_are_the_reference']:5.1f}%   "
              f"unseen solved {report['strategies'][name]['unseen_problems_solved']:5.1f}%", flush=True)

    for how in ('answer', 'twin', 'twins x3', 'waypoints', 'steps', 'steps+twin', 'reference'):
        chosen = pick(how)
        policy, n = train(items, chosen, args.seed)
        record(how, chosen, policy, n)
        if how == 'answer':
            first = policy
    # refine: the model re-ranks the traces that reach the answer, three rounds
    policy = first
    for _ in range(3):
        chosen = []
        for i in items:
            pool = i['hits'][:8]
            chosen.append(max(pool, key=lambda h: likelihood(i, h[2], policy))[2] if pool else None)
        policy, n = train(items, chosen, args.seed)
    record('refine', chosen, policy, n)

    # a family left out of training: unseen combinations of steps
    report['family_left_out'] = {}
    for name in ('mul_sub', 'sub_mul', 'add_div', 'two_mul_add', 'dozen_sub'):
        kept = [i for i in items if i['p']['family'] != name]
        policy, _ = train(kept, [i['gold'] for i in kept], args.seed)
        held = [p for p in test_set if p['family'] == name]
        right, _, _ = solved(policy, held)
        report['family_left_out'][name] = {'problems': len(held), 'solved': round(100 * right / max(len(held), 1), 1)}
        print(f"left out {name:12s} solved {report['family_left_out'][name]['solved']:5.1f}%", flush=True)

    # damaged circuits, in training and in testing alike
    report['damaged_circuits'] = {}
    for rate in (0.0, 0.1, 0.3, 0.5):
        noise = random.Random(args.seed + 17)
        for p in train_set + test_set:
            p['damaged'] = damage(p['sop'], rate, noise) if rate else None
        noisy = [prepare(p, rng) for p in train_set] if rate else items
        policy, _ = train(noisy, [i['gold'] for i in noisy], args.seed)
        right, _, _ = solved(policy, test_set)
        report['damaged_circuits'][str(rate)] = round(100 * right / len(test_set), 1)
        print(f"damaged sentences {rate:.0%}: unseen solved {report['damaged_circuits'][str(rate)]:5.1f}%", flush=True)
    for p in train_set + test_set:
        p['damaged'] = None
    report['seconds'] = round(time.time() - t0, 1)
    print(f"{report['seconds']} s")
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
