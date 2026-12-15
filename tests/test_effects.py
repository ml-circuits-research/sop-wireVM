"""Exercise the dialogue VM on preserved readings, with an isolated renderer double."""
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np

from wirevm.tools.effects import (
    EffectIndex, ResultSession, match_effects, lookup, revealed, new_coordinates,
    distinctive_terms, echo_coordinates, boolean_anchors, boolean_echo,
)

with gzip.open(Path(__file__).resolve().parents[1]/'readings/dialogue-rvss.jsonl.gz', 'rt') as f:
    READ = {r['text']: r['sop'] for r in map(json.loads, f)}

Q = 'What is my name?'


class Checked:
    def renderer(self):
        return self

    def _realize(self, text, default):
        return dict(output=text, sop=READ[text]) if text in READ else default


class Effects(unittest.TestCase):
    def test_competing_spans(self):
        row = dict(a='Rome', b='Rome', c='the museum', d='museum', e='Nina', f='Oscar')
        self.assertEqual(match_effects(row, 'Nina and Oscar at the Museum in ROME.', {'f'}),
                         ({'e'}, {'a', 'b', 'c', 'd'}, {'f'}))
        self.assertEqual(match_effects(row, 'Ninaz!', set()), (set(), set(), set()))

    def test_automatic_teaching_signal(self):
        data = [dict(x='red', y='north', z='cold'), dict(x='blue', y='south', z='cold')]
        visible = revealed(data, 'xyz', 'Red.')
        self.assertEqual(visible, (('x', ('red',)),))
        obs = dict(rows=data, visible=visible)
        self.assertEqual(new_coordinates(obs, 'xyz', 'Red, north and cold.'), {'y', 'z'})
        self.assertEqual(new_coordinates(obs, 'xyz', 'South.'), set())
        self.assertEqual(revealed([dict(a='3', b='3')], 'ab', '3.'), ())

    def test_echo_requires_both_mentions_and_support(self):
        schema = dict(has_alpha='Shared first', has_beta='Shared second')
        owners = distinctive_terms(schema)
        self.assertNotIn('shared', owners)
        self.assertNotIn('has', owners)
        a, b = dict(has_alpha='False', has_beta='True'), dict(has_alpha='True', has_beta='True')
        obs = dict(utterance='Alpha and beta?', rows=[a, b], visible=[])
        self.assertEqual(echo_coordinates(obs, schema, 'First, second.', owners), {'has_beta'})
        self.assertEqual(echo_coordinates(obs, schema, 'Shared.', owners), set())
        self.assertEqual(echo_coordinates(dict(obs, rows=[]), schema, 'First.', owners), set())
        obs['rows'] = [a]
        self.assertEqual(echo_coordinates(obs, schema, 'First.', owners), {'has_alpha'})
        obs['visible'] = [('has_alpha', ['False'])]
        self.assertEqual(echo_coordinates(obs, schema, 'First.', owners), set())
        obs['utterance'] = 'First?'
        self.assertEqual(echo_coordinates(obs, schema, 'Second.', owners), set())

    def test_restricted_echo(self):
        axes = dict(alpha='one aa common', beta='two')
        owners = boolean_anchors(dict(main=axes, x={'foo':'common'}, y={'bar':'common'}))['main']
        self.assertNotIn('common', owners)
        self.assertNotIn('aa', owners)
        obs = dict(utterance='Alpha beta?', rows=[dict(alpha='FALSE', beta='north')], visible=[])
        self.assertEqual(boolean_echo(obs, axes, 'One two.', owners), {'alpha'})
        self.assertEqual(boolean_echo(obs, axes, 'Common two.', owners), set())
        obs['rows'].append(dict(alpha='true', beta='north'))
        self.assertEqual(boolean_echo(obs, axes, 'One two.', owners), set())

    def test_only_consensus_survives(self):
        records = [dict(a='x', b='y'), dict(a='x')]
        self.assertEqual(lookup('ab', records, [], 'a'), {'a': 'x'})
        self.assertEqual(lookup('ab', records, [], 'ab'), {})
        self.assertEqual(lookup('ab', records, [('a', ['z'])], 'a'), {})
        self.assertEqual(lookup('ab', records, [('b', ['y'])], 'ab'), records[0])
        self.assertEqual(lookup('ab', records, [], 'c'), {})

    def test_reassignment(self):
        a = EffectIndex('ab')
        b = EffectIndex(('right', 'left'))
        scorer = lambda x: x[:, 5] - 0.5  # Count of unambiguous effects with empty vocabulary
        self.assertEqual(a.project(READ[Q], [], (), scorer), ())
        a.observe(READ[Q], [dict(a='A', b='B')], [], 'A.')
        b.observe(READ[Q], [dict(left='A', right='B')], [], 'A.')
        np.testing.assert_equal(a.features(READ[Q], [], ()), b.features(READ[Q], [], ())[::-1])
        self.assertEqual(a.project(READ[Q], [], (), scorer), ('a',))
        self.assertEqual(b.project(READ[Q], [], (), scorer), ('left',))

    def setUp(self):
        self.bot = SimpleNamespace(reader=SimpleNamespace(read=lambda ts: [READ[t] for t in ts]),
                                   surfaces=Checked(), kb={}, history={}, index=0,
                                   respond=lambda user: dict(text='fallback'))
        index = EffectIndex('ab')
        index.observe(READ[Q], [dict(a='X', b='Y')], [], 'X, Y.')
        self.session = ResultSession(self.bot, index, (), lambda x: np.ones(len(x)))

    def test_source_changes_but_history_remains(self):
        records = [dict(a='My name is Nina', b='Thank you')]
        self.session.attach(records, [])
        records[0]['a'] = 'Your name is Oscar'
        first = self.session.ask(Q)
        self.assertEqual(first['sentences'], ['My name is Nina.', 'Thank you.'])
        self.assertEqual([c.type for c in self.session.calls],
                         ['tool.consult', 'tool.remind', 'tool.say', 'tool.halt']*2)
        before = dict(self.bot.history)
        self.session.attach(records, [])
        second = self.session.ask(Q)
        self.assertEqual(second['sentences'], ['Your name is Oscar.', 'Thank you.'])
        self.assertNotEqual(first['source'], second['source'])
        self.assertEqual(self.bot.index, 4)
        self.assertEqual([self.bot.history['u'+str(i)].get('speaker') for i in range(4)],
                         ['user', 'assistant']*2)
        self.assertTrue(all(self.bot.history[k] is v for k, v in before.items()))

    def test_incomplete_is_atomic(self):
        for record, reason in [(dict(a='Thank you'), 'unavailable'),
                               (dict(a='Thank you', b='UNKNOWN'), 'uncertified')]:
            self.session.attach([record], [])
            result = self.session.ask(Q)
            self.assertFalse(result['grounded'])
            self.assertEqual(result['reason'], reason)
            self.assertEqual(self.session.calls, [])
            self.assertEqual((self.bot.index, self.bot.history), (0, {}))
