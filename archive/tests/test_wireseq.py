"""Wires and texts as tokens (wirevm/wireseq.py), text-to-text rows (wirevm/textdata.py), DS33."""
import gzip
import json
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, ROOT)
from wirevm import textdata, wireseq, wirelm                                  # noqa: E402
from wirevm.sop import parse, serialize                                      # noqa: E402


def kept_readings(n=300):
    out = []
    with gzip.open(os.path.join(ROOT, 'readings', 'tests.jsonl.gz'), 'rt') as fh:
        for line in fh:
            row = json.loads(line)
            if row['sop']:
                out.append(row)
            if len(out) >= n:
                break
    return out


def same_up_to_ids(a, b):
    names = {x.id: y.id for x, y in zip(a, b)}
    return len(a) == len(b) and all(
        x.type == y.type and [(k, kind, names.get(v, v) if kind == 'ref' else v) for k, kind, v in x.slots] == y.slots
        for x, y in zip(a, b))


class Tokens(unittest.TestCase):
    def test_circuits_and_texts_come_back_exactly(self):
        for row in kept_readings():
            wires = parse(row['sop'])
            back, problems = wireseq.tokens_to_wires(wireseq.wires_to_tokens(wires))
            self.assertEqual(problems, [])
            self.assertTrue(same_up_to_ids(wires, back), row['text'])
            self.assertEqual(wireseq.join(wireseq.words(row['text'])), re.sub(r'\s+', ' ', row['text'].strip()))

    def test_spacing_is_kept(self):
        for text in ('It costs $18.00 an hour.', 'Mr. Benson bought 12 tickets, then 3 more.', 'a 120-page book (new)'):
            self.assertEqual(wireseq.join(wireseq.words(text)), text)

    def test_a_malformed_output_is_named_not_repaired(self):
        tokens = ['<w>', 'T:x.thing', 'K:of', 'P:7', 'K:name', 'Ana', '<e>', 'stray']
        wires, problems = wireseq.tokens_to_wires(tokens)
        self.assertEqual(len(wires), 1)
        self.assertTrue(any('points to no wire' in p for p in problems))
        self.assertTrue(any('stray' in p for p in problems))

    def test_the_vocabulary_has_pointers_and_unknowns(self):
        v = wireseq.Vocabulary(['Ana', 'K:head'])
        self.assertEqual(v.decode(v.encode(['Ana', 'P:3', 'never-seen'])), ['Ana', 'P:3', '<unk>'])


class Rows(unittest.TestCase):
    def test_calculator_notes_become_chained_tool_calls(self):
        calls = textdata.Calls()
        self.assertEqual(calls.note('48/2'), 'c1')
        self.assertEqual(calls.note('48+24'), 'c2')
        self.assertEqual(serialize(calls.wires), '@c1 tool.div a="48" b="2"\n@c2 tool.add a="48" b=$c1')
        self.assertIsNone(calls.note('2**3'))
        self.assertIsNone(calls.note('max(3, 4)'))

    def test_sentences_are_cut_at_stops(self):
        self.assertEqual(textdata.sentences('Ana has 3 cats. Dan has 2. How many?'), ['Ana has 3 cats.', 'Dan has 2.', 'How many?'])

    def test_every_task_gives_input_and_output_tokens(self):
        a, b = [r['sop'] for r in kept_readings(2)]
        rows = [{'task': 'realize', 'input': a, 'text': 'x'},
                {'task': 'document', 'circuits': [a, b]},
                {'task': 'continue', 'context': [a], 'output': b},
                {'task': 'explain', 'input': a, 'calls': ['@c1 tool.add a="1" b="2"'], 'answer': '3',
                 'steps': [{'calls': ['c1'], 'output': b}]}]
        for row in rows:
            src, tgt, offset = wirelm.pair(row)
            self.assertTrue(src and tgt, row['task'])
            if row['task'] in ('continue', 'explain'):
                wires, problems = wireseq.tokens_to_wires(tgt, offset)
                self.assertEqual(problems, [], row['task'])
        wires, _ = wireseq.tokens_to_wires(wirelm.pair(rows[3])[1], len(parse(a)))
        self.assertEqual([w.type for w in wires][0], 'tool.add')
        self.assertEqual(wires[-1].type, 'tool.halt')

    def test_a_reply_is_the_next_turn_with_pointers_into_the_conversation(self):
        a, b = [r['sop'] for r in kept_readings(2)]
        turns = [{'role': 'user', 'circuits': [a]}, {'role': 'assistant', 'circuits': [b, a]}]
        whole = wirelm.pair({'task': 'dialogue', 'turns': turns})[1]
        src, tgt, offset = wirelm.pair({'task': 'reply', 'context': turns[:1], 'turn': turns[1]})
        self.assertEqual(src[1:] + tgt, whole)
        self.assertEqual(offset, 1 + len(parse(a)))
        wires, problems = wireseq.tokens_to_wires(tgt, offset)
        self.assertEqual(problems, [])
        self.assertEqual((wires[0].type, wires[0].get('role')), ('doc.turn', 'assistant'))
        self.assertEqual(len(wires), 1 + len(parse(b)) + len(parse(a)))


if __name__ == '__main__':
    unittest.main()
