"""One shared dataset for every architecture: built once, saved, read by all.

Each row is one problem with the sequence of calls that solves it, verified by running it on the machine:

  id, kind, family, split     what kind of task, which family of it, and which part of the dataset
  text                        the text soplang-nlu read (the question, for deduction tasks)
  sop                         the circuit the machine loads: the reading of the text, and for deduction tasks
                              the facts, given as wires
  answer                      a number, or a fact (`kin.grandparent who="Ana" of="Mia"`)
  calls                       the verified calls, [[TWire, {parameter: wire id or ["result", n]}], ...]

Kinds of task (none is solved by a rule written for it; every label is a sequence of calls checked by running):

  arithmetic   word problems with one to three operations (wirevm/toy.py, 10 families)
  lookup       word problems that need a constant from the knowledge base (a dozen, a week, a pair)
  remainder    "how many are left over" and its contrasts (schemas/teach/rem.sop): tool.rem
  comparison   "how many does the one with more have" and its contrasts (schemas/teach/max.sop): tool.max
  deduction    family relations: parent facts given as wires, a question read from text; tool.deduce runs the
               rules of worlds/kin/rules.sop (knowledge, as in a book)

Splits:

  train               the only rows any architecture trains on
  test                the same families, other problems
  held_out_family     a family never trained on: arithmetic `mul_sub`, deduction `kin_uncle`
  held_out_words      the same templates with other names and things (remainder, comparison)
  held_out_wording    a way of asking never trained on (remainder, comparison)

    python3 -m wirevm.datasets build [--name mix-v1]      writes datasets/<name>.jsonl.gz and datasets/<name>.json
"""
import argparse
import gzip
import hashlib
import json
import os
import random
import sys
from collections import Counter

from . import reading, search, toy
from .kb import MemoryKB
from .twires import TWIRES, load_tools
from .vm import VM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(ROOT, 'datasets')
KB = MemoryKB(toy.KB)
KB_WIRES = {'dozen': 'k.dozen', 'week': 'k.week', 'pair': 'k.pair'}
LOOKUP = ('dozen', 'dozen_sub', 'week', 'pairs')
HELD_OUT = {'arithmetic': 'mul_sub', 'deduction': 'kin_uncle'}
TEACH = {'remainder': 'schemas/teach/rem.sop', 'comparison': 'schemas/teach/max.sop'}
SPLIT_OF_TEACH = {'train': 'train', 'test_numbers': 'test', 'test_words': 'held_out_words',
                  'test_wording': 'held_out_wording'}


def tools(sopworld=None):
    """Register every tool the dataset's calls use. The deduction engine needs a soplang-words-lib checkout."""
    for module in ('wirevm.tools.remainder', 'wirevm.tools.maximum'):
        load_tools(module)
    if 'tool.deduce' not in TWIRES:
        root = sopworld or os.environ.get('SOPWORLD_ROOT')
        if not root:
            raise RuntimeError('deduction tasks need SOPWORLD_ROOT (a soplang-words-lib checkout)')
        from .tools.engine import SopworldEngine, register_engine
        register_engine('tool.deduce', SopworldEngine(root, os.path.join(ROOT, 'worlds/kin/rules.sop'),
                                                      [os.path.join(ROOT, 'worlds/kin/words.sop')]))


def machine(row):
    vm = VM(kb=KB)
    vm.load(row['sop'])
    return vm


def as_json(calls):
    return [[name, {k: list(v) if isinstance(v, tuple) else v for k, v in params.items()}] for name, params in calls]


def from_json(calls):
    return [(name, {k: tuple(v) if isinstance(v, list) else v for k, v in params.items()}) for name, params in calls]


def replays(row):
    vm = machine(row)
    try:
        search.replay(vm, from_json(row['calls']))
    except Exception:
        return False
    return vm.halted and search.same_answer(vm.answer, row['answer'])


# ---- the kinds -------------------------------------------------------------------------------------------------
def arithmetic(seed, n_train, n_test):
    families = [f for f in toy.FAMILIES]
    rng = random.Random(f'arithmetic:{seed}')
    rows = []
    data = toy.dataset(n_train + n_test, seed, families=[f for f in families if f != HELD_OUT['arithmetic']])
    held = toy.dataset(n_test // 3, seed + 1000, families=[HELD_OUT['arithmetic']])
    for n, p in enumerate(data + held):
        if not p['sop']:
            continue
        vm = machine(p)
        leaves = search.leaves_of(vm, rng)
        calls = search.compile_trace(search.gold_expression(p['program'], leaves, KB_WIRES), leaves,
                                     {i: k for k, i in enumerate(vm.wmem)})
        split = 'held_out_family' if p['family'] == HELD_OUT['arithmetic'] else ('train' if n < n_train else 'test')
        rows.append({'kind': 'lookup' if p['family'] in LOOKUP else 'arithmetic', 'family': p['family'], 'split': split,
                     'text': p['text'], 'sop': p['sop'], 'answer': p['answer'], 'calls': as_json(calls)})
    return rows


def taught(kind, seed, counts):
    from .teach import data as D, spec as S
    spec = S.load(os.path.join(ROOT, TEACH[kind]))
    load_tools(spec.plugin)
    generated = S.generate(spec, counts, seed)
    D.discover(spec, generated, seed)
    rows = []
    for split, problems in generated.items():
        if split not in SPLIT_OF_TEACH:
            continue
        for p in problems:
            if 'trace' in p:
                rows.append({'kind': kind, 'family': p['template'], 'split': SPLIT_OF_TEACH[split], 'text': p['text'],
                             'sop': p['sop'], 'answer': p['answer'], 'calls': p['trace']})
    return rows


def deduction(seed, n_train, n_test):
    """Parent facts as wires; the question read from text; the calls found by search.find_calls."""
    rng = random.Random(f'deduction:{seed}')
    families = [f for f in toy.LOGIC if f != HELD_OUT['deduction']]
    problems = []
    for n in range(n_train + n_test + n_test // 2):
        family = rng.choice(families) if n < n_train + n_test else HELD_OUT['deduction']
        p = toy.kin_problem(rng, family)
        sentences = p['text'].split('. ')
        question = sentences[-1]
        facts = []
        for k, sentence in enumerate(sentences[:-1]):
            words = sentence.rstrip('.').split()
            facts.append(f'@f{k + 1} kin.parent who="{words[0]}" of="{words[-1]}"')
        split = 'held_out_family' if family == HELD_OUT['deduction'] else ('train' if n < n_train else 'test')
        problems.append((p, question, facts, split))
    sops = reading.read([q for _, q, _, _ in problems])
    rows = []
    for (p, question, facts, split), sop in zip(problems, sops):
        if not sop:
            continue
        row = {'kind': 'deduction', 'family': p['family'], 'split': split, 'text': question,
               'sop': '\n'.join(facts) + '\n' + sop, 'answer': p['answer']}
        calls = search.find_calls(machine(row), p['answer'], ['tool.deduce'], 1)
        if calls:
            row['calls'] = as_json(calls)
            rows.append(row)
    return rows


def build(name='mix-v1', seed=1, sopworld=None):
    tools(sopworld)
    rows = arithmetic(seed, 600, 300)
    for kind in TEACH:
        rows += taught(kind, seed, {'train': 300, 'test_numbers': 150, 'test_words': 150, 'test_wording': 150, 'probe': 0})
    rows += deduction(seed, 200, 100)
    checked = [r for r in rows if replays(r)]
    for n, r in enumerate(checked):
        r['id'] = f'{name}:{n:05d}'
    os.makedirs(FOLDER, exist_ok=True)
    path = os.path.join(FOLDER, name + '.jsonl.gz')
    with gzip.open(path, 'wt', encoding='utf-8') as fh:
        for r in checked:
            fh.write(json.dumps(r, sort_keys=True) + '\n')
    with open(path, 'rb') as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    manifest = {'name': name, 'seed': seed, 'reader': reading.reader_name(), 'rows': len(checked),
                'dropped_not_replaying': len(rows) - len(checked), 'sha256': digest,
                'by_kind_and_split': {f'{k} / {s}': n for (k, s), n in sorted(Counter((r['kind'], r['split']) for r in checked).items())},
                'twires_used': sorted({c[0] for r in checked for c in r['calls']}),
                'held_out_families': HELD_OUT, 'command': f'python3 -m wirevm.datasets build --name {name}'}
    with open(os.path.join(FOLDER, name + '.json'), 'w') as fh:
        json.dump(manifest, fh, indent=2)
        fh.write('\n')
    return manifest


def load(name='mix-v1'):
    """The rows of a built dataset, after checking that the file is the one its manifest names."""
    path = os.path.join(FOLDER, name + '.jsonl.gz')
    with open(os.path.join(FOLDER, name + '.json')) as fh:
        manifest = json.load(fh)
    with open(path, 'rb') as fh:
        if hashlib.sha256(fh.read()).hexdigest() != manifest['sha256']:
            raise ValueError(f'{path} is not the file its manifest describes')
    with gzip.open(path, 'rt', encoding='utf-8') as fh:
        return [json.loads(line) for line in fh]


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -m wirevm.datasets')
    ap.add_argument('command', choices=['build'])
    ap.add_argument('--name', default='mix-v1')
    ap.add_argument('--seed', type=int, default=1)
    args = ap.parse_args(argv)
    print(json.dumps(build(args.name, args.seed), indent=2))


if __name__ == '__main__':
    sys.exit(main())
