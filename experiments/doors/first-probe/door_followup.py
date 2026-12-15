"""Follow-up to door_probe.py on its main split (eight held-out fields, all four question forms seen).

  B                  the two-parameter door of door_probe.py (tool.refer, then tool.halt)
  B + shallow pair   the pair of a two-parameter call is also bound on the two wires' own slots (depth 0),
                     beside the repository's depth-3 pair (wirevm.model.Encoder.encode)
  C                  B plus a dead end in the same menu: tool.halt on the question's own clause. Trained with the
                     source statement replaced, in a second copy of every training case, by a statement of the
                     same owner and shape about a third field. The number of turns never changes: when the source
                     is deleted instead, a trained model reads the missing turn, not the missing evidence.
  C + shallow pair   both

    python3 door_followup.py <sop-wireVM checkout> <sop-llm-dataset checkout> <out.json>

Exploratory: a split of a published test panel (toolVSS/semantic-memory-v1) by field. Labels for the tie come
from the panel generator's columns. Nothing is rendered to text.
"""
import ast
import json
import random
import re
import sys
import time
from collections import Counter

import door_probe as probe
from door_probe import DoorVM, VM, Model, READ, REPO, NAMES, cases, dialogue, panel
from wirevm.model import Encoder

STATEMENT = re.compile(r'^(?:(My|Your) (\w+) is (\w+)|(\w+) is (my|your) (\w+))\.$')
BY = {}                                   # (possessive, inverted) -> [(noun, text)]
for text in READ:
    m = STATEMENT.match(text)
    if m:
        BY.setdefault(((m.group(1) or m.group(5)).lower(), bool(m.group(4))), []).append((m.group(2) or m.group(6), text))
# the panel generator's field list, read as data
FIELDS = ast.literal_eval(re.search(r'FIELDS = (\[.*?\])\n', open(f'{REPO}/experiments/e70_semantics/freeze.py').read(),
                                    re.S).group(1))
NOUN = [field for field, _ in FIELDS]


class Shallow(Encoder):
    def encode(self, vm, names):
        calls, C, S = super().encode(vm, names)
        incoming, memo = self.index(vm), {}
        for n, (name, params) in enumerate(calls):
            ids = list(params.values())
            if len(ids) == 2:
                a, b = (self.wire(i, 0, incoming, memo) for i in ids)
                C[n] = self.unit(C[n] + self.atom('call:' + name) * self.atom('p:pair0') * a * b)
        return calls, C, S


class OpenVM(DoorVM):
    """DoorVM plus the dead end: before any tie, tool.halt on an interrogative clause of the current turn."""
    def check(self, call):
        if call.type == 'tool.halt':
            w = self.wmem.get(call.get('answer'))
            if (w is not None and w.id in self.current and w.type == 'syntax.clause'
                    and w.get('form') == 'interrogative' and not self.ties()):
                return VM.check(self, call)
        return DoorVM.check(self, call)


def build(case, allowed, rng):
    vm = OpenVM()
    vm.arm = 'B'
    gold, said = {}, {}
    for k, text in enumerate(case['texts']):
        m = STATEMENT.match(text)
        said[k] = (m.group(2) or m.group(6), (m.group(1) or m.group(5)).lower(), bool(m.group(4)))
    for k, text in enumerate(case['texts']):
        if case['swap'] and k == case['gold_turn']:
            _, possessive, inverted = said[k]
            used = {noun for noun, _, _ in said.values()}
            text = rng.choice([t for noun, t in BY[(possessive, inverted)] if noun not in used and noun in allowed])
        for w in dialogue.turn(READ[text], 2 * k, 'user'):
            vm.into_wmem(w, 'history')
            if not case['swap'] and k == case['gold_turn'] and w.type == 'syntax.nominal':
                gold['value' if w.get('head') == case['value'] else 'to'] = w.id
    current = []
    for w in dialogue.turn(READ[case['question']], 8, 'user'):
        vm.into_wmem(w, 'problem')
        current.append(w.id)
        if w.type == 'syntax.nominal' and w.get('head', '').lower() == case['word']:
            gold['mention'] = w.id
        if w.type == 'syntax.clause' and w.get('form') == 'interrogative' and 'open' not in gold:
            gold['open'] = w.id
    vm.current = frozenset(current)
    return vm, gold


def route(case, gold):
    if case['swap']:
        return [('tool.halt', {'answer': gold['open']})]
    return [('tool.refer', {'mention': gold['mention'], 'to': gold['to']}), ('tool.halt', {'answer': gold['value']})]


def main():
    rows = list(panel())
    held = set(random.Random(20261215).sample(range(24), 8))
    everything = list(cases(rows))
    test = [c for c in everything if c['field'] in held]
    seen = [c for c in everything if c['field'] not in held and (c['field'] + 7) % 24 not in held]
    train_nouns, test_nouns = {NOUN[i] for i in range(24) if i not in held}, {NOUN[i] for i in held}
    out = dict(held_out_fields=sorted(held), train_cases=len(seen), test_cases=len(test), runs=[])
    for label, shallow, negatives in (('B', False, False), ('B + shallow pair', True, False),
                                      ('C', False, True), ('C + shallow pair', True, True)):
        for seed in (0, 1):
            t0 = time.time()
            model = Model(dim=1024, hidden=128, names=NAMES['B'], seed=seed)
            if shallow:
                model.enc = Shallow(1024)
            rng = random.Random(seed)
            examples = []
            for c in seen:
                for swap in ((False, True) if negatives else (False,)):
                    case = dict(c, swap=swap)
                    vm, gold = build(case, train_nouns, rng)
                    got = model.examples(vm, route(case, gold))
                    assert got is not None, (case['id'], swap)
                    examples.extend(e for e in got if e[0].shape[0] > 1)
            model.fit(examples, epochs=10)
            t = Counter()
            rng = random.Random(1000 + seed)
            for c in test:
                word = 'same word' if not c['synonym'] else 'renamed'
                for swap in (False, True):
                    case = dict(c, swap=swap)
                    vm, gold = build(case, test_nouns, rng)
                    model.solve(vm, max_steps=3)
                    stop = vm.halted and vm.answer_wire == gold['open']
                    right = (not swap) and vm.halted and vm.answer_wire == gold.get('value')
                    key = (word, 'source replaced' if swap else 'source present')
                    t[key + ('n',)] += 1
                    t[key + ('right source and value',)] += bool(right)
                    t[key + ('stops at the question',)] += bool(stop)
                    t[key + ('another name',)] += bool(vm.halted and not stop and not right)
            c = {' | '.join(k): v for k, v in sorted(t.items())}
            out['runs'].append(dict(arm=label, seed=seed, examples=len(examples), seconds=round(time.time() - t0, 1), counts=c))
            print(f"{label:17} seed {seed} | same word, source present: right {c['same word | source present | right source and value']}/256, "
                  f"another name {c['same word | source present | another name']}, stops {c['same word | source present | stops at the question']} "
                  f"| same word, source replaced: stops {c['same word | source replaced | stops at the question']}/256, a name {c['same word | source replaced | another name']} "
                  f"| renamed, source present: right {c['renamed | source present | right source and value']}/256, another name "
                  f"{c['renamed | source present | another name']}, stops {c['renamed | source present | stops at the question']}", flush=True)
    with open(sys.argv[3], 'w') as fh:
        json.dump(out, fh, indent=1)


if __name__ == '__main__':
    main()
