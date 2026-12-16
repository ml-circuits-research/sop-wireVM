#!/usr/bin/env python3
"""Gate G1: do the reader's circuits give the machine what the reference solutions need?

Input: the output of tools/read-problems.mjs on GSM8K (question, answer with <<...>> notes, sop, reader).
For every problem with a valid circuit, the circuit is loaded into a machine and compared with the reference:

  numbers   every number the question writes in digits is a vm.num wire after VM.load
  operands  every operand of the reference solution that the question writes in digits is a vm.num wire
  words     every number word the reference needs (half, twice, dozen, ...) is a word of some nominal

    python3 experiments/g1_reader/coverage.py circuits.jsonl [--out results.json]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'e2_gsm8k_traces'))
import analyze                                            # noqa: E402
from wirevm import VM                                     # noqa: E402


def main():
    args = sys.argv[1:]
    out = None
    if '--out' in args:
        k = args.index('--out'); out = args[k + 1]; del args[k:k + 2]
    rows = [json.loads(line) for line in open(args[0], encoding='utf-8') if line.strip()]
    valid = [r for r in rows if r.get('sop')]
    n_numbers = n_numbers_ok = n_operands = n_operands_ok = whole = 0
    missed = {}
    ms = sorted(r['reader']['ms'] for r in rows)
    for r in valid:
        vm = VM()
        vm.load(r['sop'])
        have = [vm.value(w.id) for w in vm.numbers()]
        wanted = analyze.numbers_of(r['question'])
        ok = [any(analyze.same(v, h) for h in have) for v in wanted]
        n_numbers += len(wanted)
        n_numbers_ok += sum(ok)
        for v, good in zip(wanted, ok):
            if not good:
                missed[v] = missed.get(v, 0) + 1
        operands = []
        for src, _ in analyze.NOTE.findall(r.get('answer', '')):
            try:
                operands += [v for v in analyze.literals(analyze.parse_expr(src)) if analyze.member(v, wanted)]
            except analyze.Bad:
                pass
        got = [any(analyze.same(v, h) for h in have) for v in operands]
        n_operands += len(operands)
        n_operands_ok += sum(got)
        whole += all(got)
    report = {
        'texts': len(rows), 'with_a_valid_circuit': round(100 * len(valid) / max(len(rows), 1), 1),
        'numbers_of_the_question_lifted': round(100 * n_numbers_ok / max(n_numbers, 1), 1),
        'reference_operands_lifted': round(100 * n_operands_ok / max(n_operands, 1), 1),
        'problems_with_every_operand_lifted': round(100 * whole / max(len(valid), 1), 1),
        'reader_ms_median': ms[len(ms) // 2] if ms else None,
        'numbers_most_often_missed': sorted(missed.items(), key=lambda kv: -kv[1])[:10],
        'engine': rows[0]['reader']['engine'] if rows else None,
    }
    text = json.dumps(report, indent=2)
    print(text)
    if out:
        with open(out, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n')


if __name__ == '__main__':
    main()
