"""Role, origin and temporal invariants of the operation projection."""
import gzip
import json
from pathlib import Path
import unittest

import numpy as np
from wirevm.tools import discourse as m


VOCAB = dict(acts=('offer',), shapes=(), tags=())
CONTRACT = m.Contract('s', 'move', ('x', 'y'), ('z',), False, frozenset())


def link(t, field, value):
    return m.Link(t, 's', 'offer', field, value)


class Discourse(unittest.TestCase):
    def test_two_roles_need_two_sources_even_when_the_value_is_identical(self):
        seq = [m.Event(0, (link(0, 'x', 'alpha'),)), m.Event(1, ()), m.Event(2, ())]
        missing = m.Position(seq, VOCAB)
        self.assertFalse(list(missing.supported([CONTRACT])))
        self.assertFalse(missing.possible(CONTRACT, dict(x='alpha', y='alpha')))
        seq[2] = m.Event(2, (link(2, 'y', 'alpha'),))
        state = m.Position(seq, VOCAB)
        self.assertFalse(list(m.Position(seq[-2:], VOCAB).supported([CONTRACT])))
        self.assertTrue(state.possible(CONTRACT, dict(x='alpha', y='alpha')))
        self.assertFalse(state.possible(CONTRACT, dict(x='alpha', y='other')))
        self.assertFalse(state.possible(CONTRACT, dict(x='alpha', y='alpha', extra='unknown')))
        self.assertEqual([l.step for l in m.resolve(state, CONTRACT, [-1, -1]).bindings], [0, 2])

    def test_copy_does_not_depend_on_opaque_id(self):
        seq = [m.Event(0, (link(0, 'x', 'a'), link(0, 'y', 'b'))),
               m.Event(1, (link(1, 'x', 'b'), link(1, 'z', 'a'))), m.Event(2, ())]
        state = m.Position(seq, VOCAB)
        other = m.Position(m.renamed(seq, {'a': 12, 'b': 7}), VOCAB)
        self.assertEqual(state.features(CONTRACT), other.features(CONTRACT))
        self.assertEqual([f for _, f in state.bindings(CONTRACT)],
                         [f for _, f in other.bindings(CONTRACT)])
        scores = [7, 2, 9, -3]
        self.assertEqual(dict(m.resolve(other, CONTRACT, scores).signature[1]), {'x': 12, 'y': 7})
        self.assertEqual(dict(m.resolve(state, CONTRACT, scores, True).signature[1]), {'x': 'b', 'y': 'b'})
        self.assertEqual(dict(m.resolve(state, CONTRACT, scores).signature[1]), {'x': 'a', 'y': 'b'})

    def test_reading_is_required_and_mentions_have_original_offsets(self):
        path = Path(__file__).resolve().parents[1]/'readings'/'dialogue-rvss.jsonl.gz'
        with gzip.open(path, 'rt') as f:
            rr = {r['text']: r['sop'] for r in map(json.loads, f)}
        message = 'The museum is in Rome.'
        lex = m.make_lexicon([dict(slots=[dict(name='x', possible_values=['Rome'])])], {})
        self.assertFalse(m.user(0, message, None, lex).links)
        self.assertFalse(m.user(0, message, rr['Hi!'], lex).links)
        witness, = m.user(0, message, rr[message], lex).links
        self.assertEqual(witness.span, (4, 5))
        self.assertTrue(witness.declared)
        self.assertEqual(witness.value, 'Rome')

    def test_no_hidden_rows_or_unspoken_goal(self):
        f = dict(service='s', actions=[], service_results=[{'x': 'secret'}],
                 state={'slot_values': {'x': ['secret']}})
        self.assertEqual(m.observation(1, [f]), m.Event(1, ()))
        f['service_call'] = {'method': 'm', 'parameters': {'x': 'reached'}}
        got = m.observation(1, [f])
        self.assertEqual(got.links, (m.Link(1, 's', '@call', 'x', 'reached'),))

    def test_consistent_single_and_batch(self):
        a = m.Position([m.Event(0, (link(0, 'x', 'a'), link(0, 'y', 'b')))], VOCAB)
        b = m.Position([m.Event(0, ())], VOCAB)
        for sign in (-1, 1):
            def score(rows):
                return np.full(len(rows), sign)
            states = (a, b, b, a)
            outputs = m.choose(states, (CONTRACT,), (score, score))
            for state, (batch, _) in zip(states, outputs):
                self.assertEqual(batch, m.propose(state, (CONTRACT,), score, score))
                self.assertEqual(batch is not None, state == a and sign == 1)
