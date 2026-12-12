#!/usr/bin/env python3
"""E1d: does the syntactic structure of the circuit help the model, compared with words alone?

The same problems, the same reference traces, the same model, three inputs:
  structured  the circuits of the syntax schema (as in E1)
  flat        each sentence as one nominal holding all its words, in order (what tools/flat-reader.mjs
              writes): the words without structure; for this model, the closest to working on text alone
  shuffled    the flat sentence with its words in random order: words without structure and without order

    python3 experiments/e1_toy/structure.py [--seed 1] [--out structure-seed1.json]
"""
import argparse
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R                                                    # noqa: E402
from wirevm import toy                                             # noqa: E402

WORD = re.compile(r"\d+(?:[.,:]\d+)*|[A-Za-z]+(?:'[a-z]+)?")


def flat(text, rng=None):
    lines, n = [], 0
    for sentence in re.split(r'(?<=[.?!])\s+', text.strip()):
        words = WORD.findall(sentence)
        if not words:
            continue
        if rng is not None:
            numbers = [w for w in words if w[0].isdigit()]
            others = [w for w in words if not w[0].isdigit()]
            rng.shuffle(others)
            words = others[:-1] + numbers + others[-1:] if others else numbers   # numbers keep their order
        n += 1
        form = 'interrogative' if sentence.endswith('?') else 'declarative'
        deps = ''.join(f' dependent="{w}"' for w in words[:-1])
        lines.append(f'@c{n} syntax.clause form={form} complement=$n{n}')
        lines.append(f'@n{n} syntax.nominal{deps} head="{words[-1]}"')
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--out')
    args = ap.parse_args()
    data = toy.dataset(1000, args.seed)
    report = {'seed': args.seed, 'inputs': {}}
    for name in ('structured', 'flat', 'shuffled'):
        shuffle = random.Random(args.seed + 5)
        for p in data:
            p['damaged'] = None if name == 'structured' else flat(p['text'], shuffle if name == 'shuffled' else None)
        rng = random.Random(args.seed)
        items = [R.prepare(p, rng) for p in data[:600]]
        ok = [i for i in items if i['gold'] is not None]
        policy, n = R.train(ok, [i['gold'] for i in ok], args.seed)
        right, _, fam = R.solved(policy, data[600:])
        report['inputs'][name] = {'training_steps': n, 'unseen_solved': round(100 * right / 400, 1), 'by_family': fam}
        print(f'{name:10s} unseen solved {report["inputs"][name]["unseen_solved"]:5.1f}%', flush=True)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
