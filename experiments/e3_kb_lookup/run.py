#!/usr/bin/env python3
"""E3: the KB interface, small. Two questions, no model:

  A  cost    Does a bounded lookup stay fast when the store grows, also for a label with very many wires?
             Synthetic stores of 100 thousand to 5 million wires in one SQLite file; labels drawn from a Zipf
             law, so a few labels hold a large share of the wires.
  B  words   Which lookup stage finds the label when the word of the sentence is not the label?
             Inflected forms written by hand (weeks -> week), and typing variants made by rule.

    python3 experiments/e3_kb_lookup/run.py [--sizes 100000,1000000,5000000] [--dir /tmp/e3] [--out results.json]
"""
import argparse
import json
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from wirevm.kb import MemoryKB, SqliteKB                     # noqa: E402

FORMS = {  # the word in a sentence -> the label a knowledge base would hold
    'weeks': 'week', 'days': 'day', 'hours': 'hour', 'minutes': 'minute', 'years': 'year', 'months': 'month',
    'dozens': 'dozen', 'pairs': 'pair', 'halves': 'half', 'quarters': 'quarter', 'thirds': 'third',
    'doubled': 'double', 'doubles': 'double', 'tripled': 'triple', 'triples': 'triple', 'boxes': 'box',
    'berries': 'berry', 'shelves': 'shelf', 'feet': 'foot', 'pounds': 'pound', 'ounces': 'ounce', 'cents': 'cent',
    'dollars': 'dollar', 'gallons': 'gallon', 'liters': 'liter', 'meters': 'meter', 'kilometers': 'kilometer',
    'centuries': 'century', 'decades': 'decade', 'pennies': 'penny', 'children': 'child', 'halved': 'half',
    'weekly': 'week', 'daily': 'day', 'yearly': 'year', 'monthly': 'month', 'hourly': 'hour', 'twice': 'two',
}


def part_a(sizes, folder):
    out = {}
    rng = random.Random(5)
    for n in sizes:
        path = os.path.join(folder, f'kb-{n}.sqlite')
        if os.path.exists(path):
            os.remove(path)
        labels = max(n // 10, 1000)
        weights = [1.0 / (r + 1) for r in range(labels)]
        t0 = time.time()
        kb = SqliteKB(path)
        batch, done = 200000, 0
        while done < n:
            m = min(batch, n - done)
            picks = rng.choices(range(labels), weights, k=m)
            kb.add_many(((done + i + 1, f'@k.f{done + i + 1} k.fact label="l{lab}" rel=r{i % 97} value={i % 1000}',
                          [f'l{lab}'], i) for i, lab in enumerate(picks)), near=False)
            done += m
        build = time.time() - t0
        hub = kb.db.execute('SELECT COUNT(*) FROM idx WHERE label = ?', ('l0',)).fetchone()[0]
        times = []
        for lab in rng.choices(range(labels), k=2000):               # uniform over labels: mostly rare ones
            t = time.perf_counter()
            kb.find([f'l{lab}'], 8)
            times.append((time.perf_counter() - t) * 1e6)
        hub_times = []
        for _ in range(200):
            t = time.perf_counter()
            got = kb.find(['l0'], 8)
            hub_times.append((time.perf_counter() - t) * 1e6)
        assert len(got) == 8
        kb.db.close()
        out[str(n)] = {'labels': labels, 'wires_of_the_largest_label': hub, 'build_seconds': round(build, 1),
                       'file_mb': round(os.path.getsize(path) / 1e6, 1),
                       'lookup_microseconds': {'median': round(statistics.median(times)),
                                               'p99': round(sorted(times)[int(0.99 * len(times))])},
                       'largest_label_lookup_microseconds': round(statistics.median(hub_times))}
        print(n, out[str(n)], flush=True)
        os.remove(path)
    return out


def part_b():
    rng = random.Random(9)
    bases = sorted(set(FORMS.values()))
    kb = MemoryKB('\n'.join(f'@k.{b} k.word word="{b}"' for b in bases))
    typos = {}
    for b in bases:
        if len(b) >= 5:
            i = rng.randrange(1, len(b) - 1)
            typos[b[:i] + b[i] + b[i:]] = b                           # a doubled letter
            j = rng.randrange(1, len(b) - 1)
            typos[b[:j] + b[j + 1:]] = b                              # a dropped letter
    out = {}
    for name, cases in (('inflected_forms', FORMS), ('typing_variants', typos)):
        row = {'cases': len(cases)}
        for upto in (('exact',), ('exact', 'normal'), ('exact', 'normal', 'near')):
            right = wrong = 0
            for word, base in cases.items():
                got = [w.get('word') for w in kb.find([word], 3, upto=upto)]
                right += base in got
                wrong += bool(got) and base not in got
            row['+'.join(upto)] = {'found': round(100 * right / len(cases), 1), 'another_label_instead': round(100 * wrong / len(cases), 1)}
        out[name] = row
        print(name, row, flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sizes', default='100000,1000000,5000000')
    ap.add_argument('--dir', default='/tmp/e3')
    ap.add_argument('--out')
    args = ap.parse_args()
    os.makedirs(args.dir, exist_ok=True)
    report = {'words': part_b(), 'cost': part_a([int(x) for x in args.sizes.split(',')], args.dir)}
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')


if __name__ == '__main__':
    main()
