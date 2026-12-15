"""Feasibility probe on the frozen E70 memory panel (toolVSS/semantic-memory-v1), readings kept in the repository.

Question: with every earlier turn in working memory as the reader wrote it (no session extractor, no lookup), can
the repository's own next-call model learn to reach the right source?

  arm A  one-parameter exit:  tool.halt answer=<a nominal of an earlier turn>
  arm B  two-parameter door:  tool.refer mention=<a nominal of the question> to=<a nominal of an earlier turn>
                              (the contract of schemas/proposed/meaning.sop), then tool.halt, legal only on a
                              nominal that shares a clause with the tied one

Exploratory: a split of a published test panel by field, never a result on the panel's own protocol.
"""
import csv
import glob
import gzip
import json
import random
import sys
import time
from collections import Counter

import numpy as np

REPO, DATA = sys.argv[1], sys.argv[2]
sys.path.insert(0, REPO)
from wirevm import VM, schema                                   # noqa: E402
from wirevm.model import Model                                  # noqa: E402
from wirevm.sop import REF, Wire                                # noqa: E402
from wirevm.tools import dialogue                               # noqa: E402
from wirevm.twires import TWIRES, register                      # noqa: E402
from wirevm.vm import Refused                                   # noqa: E402

schema.add_file(f'{REPO}/schemas/proposed/meaning.sop')         # tool.refer mention=nominal to=nominal


def refer(vm, call):
    w = Wire(vm.new_id('d'), 'meaning.same', [('mention', REF, call.get('mention')), ('to', REF, call.get('to')),
                                              ('by', REF, call.id)])
    vm.into_wmem(w, call.id)
    return [w.id]


if 'tool.refer' not in TWIRES:
    register('tool.refer', None, refer, tier=3)


class DoorVM(VM):
    """arm 'A': halt on a nominal of an earlier turn. arm 'B': one tie from the current turn to an earlier one,
    then halt only on a nominal that shares a clause with the tied nominal. Nothing here names a word or a key
    of the reader beyond the reference structure."""
    arm, current = 'B', frozenset()

    def fork(self):
        new = super().fork()
        new.arm, new.current = self.arm, self.current
        return new

    def ties(self):
        return [w for w in self.wmem.values() if w.type == 'meaning.same']

    def check(self, call):
        reason = super().check(call)
        if reason:
            return reason
        if call.type == 'tool.refer':
            if self.ties():
                return 'one tie'
            if call.get('mention') not in self.current or call.get('to') in self.current:
                return 'from the current turn to an earlier one'
        if call.type == 'tool.halt':
            answer = call.get('answer')
            if self.wmem[answer].type != 'syntax.nominal' or answer in self.current:
                return 'a nominal of an earlier turn'
            if self.arm == 'B':
                tied = {t.get('to') for t in self.ties()}
                if answer in tied:
                    return 'the tied nominal itself'
                for w in self.wmem.values():
                    if w.type == 'syntax.clause':
                        refs = {v for _, v in w.refs()}
                        if answer in refs and refs & tied:
                            return None
                return 'no tie reaches it'
        return None


def panel():
    for path in sorted(glob.glob(f'{DATA}/dataset/toolVSS/semantic-memory-v1/part-*.csv.gz')):
        with gzip.open(path, 'rt', newline='') as fh:
            yield from csv.DictReader(fh)


READ = {}
with gzip.open(f'{REPO}/readings/e70-memory-rvss.jsonl.gz', 'rt') as fh:
    for line in fh:
        row = json.loads(line)
        READ[row['text']] = row['sop']


def cases(rows, drop_source=False):
    """One case per question: the four statements as four user turns, then the question."""
    for r in rows:
        i, flip, inverted, pattern, synonym = (int(x) for x in r['id'].split('-'))
        for who in ('user', 'assistant'):
            gold_turn, value, question = int(r[who + '_turn']), r[who + '_value'], r[who + '_question']
            texts = [r[f's{k}'] for k in range(4)]
            yield dict(id=r['id'], who=who, field=i, inverted=inverted, pattern=pattern, synonym=synonym,
                       texts=texts, question=question, gold_turn=gold_turn, value=value,
                       word=(r['alias'] if synonym else r['field']), drop=drop_source)


def machine(case, arm):
    vm = DoorVM()
    vm.arm = arm
    gold = {}
    for k, text in enumerate(case['texts']):
        if case['drop'] and k == case['gold_turn']:
            continue
        for w in dialogue.turn(READ[text], 2 * k, 'user'):
            vm.into_wmem(w, 'history')
            if k == case['gold_turn'] and w.type == 'syntax.nominal':
                gold['value' if w.get('head') == case['value'] else 'to'] = w.id
    current = []
    for w in dialogue.turn(READ[case['question']], 8, 'user'):
        vm.into_wmem(w, 'problem')
        current.append(w.id)
        if w.type == 'syntax.nominal' and w.get('head', '').lower() == case['word']:
            gold['mention'] = w.id
    vm.current = frozenset(current)
    return vm, gold


def trace(gold, arm):
    halt = ('tool.halt', {'answer': gold['value']})
    return [halt] if arm == 'A' else [('tool.refer', {'mention': gold['mention'], 'to': gold['to']}), halt]


NAMES = {'A': ['tool.halt'], 'B': ['tool.halt', 'tool.refer']}


def fit(train, arm, seed):
    model = Model(dim=1024, hidden=128, names=NAMES[arm], seed=seed)
    examples, illegal, menu = [], 0, []
    for case in train:
        vm, gold = machine(case, arm)
        got = model.examples(vm, trace(gold, arm))
        if got is None:
            illegal += 1
            continue
        menu.append(got[0][0].shape[0])
        examples.extend(e for e in got if e[0].shape[0] > 1)        # a forced step teaches nothing
    model.fit(examples, epochs=10)
    return model, dict(examples=len(examples), illegal=illegal, first_menu=round(float(np.mean(menu)), 1))


def best(model, vm):
    """The first decision: (call, probability, raw score)."""
    calls, C, S = model.enc.encode(vm, model.menu_names())
    scores = model.forward(C, S)[2]
    p = model.softmax(scores)
    i = int(np.argmax(p))
    return calls[i], float(p[i]), float(scores[i])


def run(model, case, arm):
    vm, gold = machine(case, arm)
    call, p, raw = best(model, vm)
    answer = model.solve(vm, max_steps=3)
    head = vm.wmem[vm.answer_wire].get('head') if vm.halted else None
    right = (not case['drop']) and vm.halted and vm.answer_wire == gold.get('value')
    return dict(right=bool(right), head=head, p=p, raw=raw, answered=bool(vm.halted))


def main():
    rows = list(panel())
    assert len(rows) == 768 and all(t in READ and READ[t] for r in rows for t in
                                    [r['s0'], r['s1'], r['s2'], r['s3'], r['user_question'], r['assistant_question']])
    rng = random.Random(20261215)
    held = set(rng.sample(range(24), 8))
    out = dict(held_out_fields=sorted(held), runs=[])
    everything = list(cases(rows))
    test = [c for c in everything if c['field'] in held]
    # a training session never shows a held-out field, not even as the distractor statement
    seen = [c for c in everything if c['field'] not in held and (c['field'] + 7) % 24 not in held]
    for hold_pattern in (None, 0, 1, 2, 3):
        train = [c for c in seen if c['pattern'] != hold_pattern]
        probe = [c for c in test if hold_pattern is None or c['pattern'] == hold_pattern]
        for arm in ('A', 'B'):
            for seed in (0, 1):
                t0 = time.time()
                model, info = fit(train, arm, seed)
                got = [(c, run(model, c, arm)) for c in probe]
                # threshold on the first decision's raw score: accept 95% of the training cases
                cut = float(np.percentile([run(model, c, arm)['raw'] for c in train[::4]], 5))
                absent = [(c, run(model, dict(c, drop=True), arm)) for c in probe]
                tally = Counter()
                for c, r in got:
                    key = ('same word' if not c['synonym'] else 'renamed', 'inverted' if c['inverted'] else 'direct')
                    tally[key + ('n',)] += 1
                    tally[key + ('right',)] += r['right']
                    tally[key + ('right, accepted',)] += r['right'] and r['raw'] >= cut
                for c, r in absent:
                    key = ('same word' if not c['synonym'] else 'renamed', 'source removed')
                    tally[key + ('n',)] += 1
                    tally[key + ('a name given',)] += r['answered']
                    tally[key + ('a name given, accepted',)] += r['answered'] and r['raw'] >= cut
                row = dict(arm=arm, seed=seed, held_out_pattern=hold_pattern, train_cases=len(train),
                           test_cases=len(probe), seconds=round(time.time() - t0, 1), **info,
                           counts={' | '.join(k): v for k, v in sorted(tally.items())})
                out['runs'].append(row)
                print(json.dumps(row), flush=True)
    with open(sys.argv[3], 'w') as fh:
        json.dump(out, fh, indent=1)


if __name__ == '__main__':
    main()
