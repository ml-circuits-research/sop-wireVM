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


class Choices(unittest.TestCase):
    def setUp(self):
        from wirevm.tools.clarification import Clarification
        bot = SimpleNamespace(reader=SimpleNamespace(read=lambda ts: [READ[t] for t in ts]),
                              surfaces=Checked(), kb={}, history={}, index=0)
        index = EffectIndex('xyab')
        index.observe(READ[Q], [dict(a='A', b='B')], [], 'A, B.')
        self.session = ResultSession(bot, index, (), lambda x: np.array([-1,-1,1,1]))
        self.rows = [dict(x='left', y='1', a='Thank you', b='My name is Nina'),
                     dict(x='right', y='2', a='Thank you', b='Your name is Oscar')]
        self.session.attach(self.rows, [('x', ['left', 'right'])])
        self.walker = Clarification(self.session, public='x')

    def test_selection_is_an_intersection(self):
        s, w = self.session, self.walker
        before = s.source
        menu = w.ask(Q)
        self.assertEqual(menu['options'], ('left', 'right'))
        self.assertEqual(s.calls, [])
        self.assertEqual(s.bot.history, {})
        self.assertEqual(w.choose(menu['token'], 'elsewhere')['reason'], 'unknown_choice')
        self.assertEqual(s.source, before)
        answer = w.choose(menu['token'], 'right')
        self.assertEqual(answer['values'], dict(a='Thank you', b='Your name is Oscar'))
        self.assertEqual(answer['choices'], (('x', 'right'),))
        self.assertEqual(answer['previous_source'], before)
        self.assertNotEqual(answer['source'], before)
        self.assertEqual(s.facts, [('x', ('right',))])
        self.assertEqual(s.bot.evidence, (s.source, ('a','b')))
        self.assertEqual(s.bot.index, 2)
        self.assertEqual(w.choose(menu['token'], 'left')['reason'], 'expired')
        self.assertTrue(w.ask(Q)['grounded'])

    def test_inaccessible_or_unverified(self):
        from wirevm.tools.clarification import Clarification
        s = self.session
        for public in ('', 'ab'):
            self.assertEqual(Clarification(s, public=public).ask(Q)['reason'], 'unavailable')
        s.attach([self.rows[0], dict(self.rows[1], b='UNKNOWN')], [])
        self.assertEqual(self.walker.ask(Q)['reason'], 'branch_uncertified')
        self.assertFalse(s.bot.history)
        self.assertFalse(s.calls)

    def test_stale_and_cancelled(self):
        s, w = self.session, self.walker
        token = w.ask(Q)['token']
        s.attach(s.records, s.facts)
        self.assertEqual(w.choose(token,'left')['reason'], 'stale')
        token = w.ask(Q)['token']
        w.cancel()
        current = w.ask(Q)['token']
        self.assertEqual(w.choose(token,'left')['reason'], 'expired')
        s.records[0]['b'] = 'Unknown'
        self.assertEqual(w.choose(current,'right')['reason'], 'stale')
        self.assertFalse(s.bot.history)

    def test_only_split_when_values_require_it(self):
        from wirevm.tools.clarification import path
        records = self.rows
        self.assertEqual(path('xyab', records, 'a', 'x').depth, 0)
        self.assertIsNone(path('xyab', records, 'aab', 'xy'))
        self.assertIsNone(path('xyab', [*records, dict(x='third', a='Z')], 'ab', 'x'))
        self.assertIsNone(path('xyab', [dict(r, x='0') for r in records], 'ab', 'x'))
        self.assertIsNone(path('xyab', [dict(x=str(i), a=str(i)) for i in range(9)], 'a', 'x'))

    def test_conditional_second_step(self):
        from wirevm.tools.clarification import path
        rows = [dict(x='0', y='0', a='A'), dict(x='0', y='1', a='B'),
                dict(x='1', z='0', a='C'), dict(x='1', z='1', a='D')]
        self.assertIsNone(path('xyza', rows, 'a', 'xyz', 1))
        plan = path('xyza', rows, 'a', 'xyz')
        self.assertEqual((plan.field, plan.depth, plan.total), ('x',2,8))
        self.assertEqual([c.field for _, c in plan.branches], ['y', 'z'])
        self.assertEqual(path('xyza', rows[::-1], 'a', 'zyx'), plan)

    def test_joint_information_and_atomic_choices(self):
        from wirevm.tools.clarification import Clarification
        s = self.session
        rows = [dict(self.rows[x^y], x=str(x), y=str(y)) for x in (0,1) for y in (0,1)]
        s.attach(rows, [])
        w = Clarification(s, public='xy')
        first = w.ask(Q)
        second = w.choose(first['token'], '1')
        self.assertEqual((first['field'], second['field']), ('x','y'))
        self.assertFalse(s.bot.history or s.facts)
        self.assertEqual(w.choose(first['token'],'0')['reason'], 'expired')
        self.assertEqual(w.choose(second['token'], '1')['values']['b'], self.rows[0]['b'])
        self.assertEqual(s.facts, [('x', ('1',)), ('y', ('1',))])


class MentionLinks(unittest.TestCase):
    def test_public_and_support_evidence(self):
        from wirevm.tools.mention_links import Links, PUBLIC, mentions
        fields = {'left': 'My name is Nina.', 'right': 'Thank you.'}
        index = Links(fields,{})
        sop = READ[Q]
        ms = mentions(sop)
        pos, = [i for i,m in enumerate(ms) if m[0]=='name']
        self.assertEqual([r for _,r in ms[pos][2]], ['subject'])
        before = index.features(sop)
        self.assertTrue(before[0,pos,1] > 0)
        self.assertEqual(before[1,pos,1], 0)
        self.assertFalse(before[:,:,PUBLIC:].any())
        index.observe(sop,dict(rows=[dict(left='X',right='Y')],visible=[],utterance=Q),'X.')
        index.observe(READ['Thank you.'],
                      dict(rows=[dict(left='X',right='Y')],visible=[],utterance='Thank you.'),'Y.')
        after = index.features(sop)
        np.testing.assert_equal(before[:,:,:PUBLIC], after[:,:,:PUBLIC])
        self.assertTrue(after[0,pos,-1] > after[1,pos,-1])

    def test_linked_projection_equivariance(self):
        from wirevm.tools.mention_links import LinkedMap, LinkedProjection
        from hashlib import sha256
        root = Path(__file__).resolve().parents[1]
        weights = root/'models/toolVSS/linked.npz'
        reference = json.loads((root/'experiments/effects/linked-live.json').read_text())
        self.assertEqual(sha256(weights.read_bytes()).hexdigest(), reference['sha256'])
        with np.load(weights, allow_pickle=False) as f:
            model = LinkedProjection(f)
        schema = dict(left='My name is Nina.', right='Thank you.')
        outcomes = []
        for keys in (list(schema),list(schema)[::-1]):
            fields = {k:schema[k] for k in keys}
            m = LinkedMap(fields,READ,{})
            m.observe(READ[Q], dict(rows=[dict(left='X',right='Y')],visible=[],utterance=Q),'X.')
            outcomes.append(set(m.project(READ[Q],[],model.vocabulary,model)))
            self.assertEqual(m.project(None,[],model.vocabulary,model),())
        self.assertEqual(*outcomes)


class QuotedResults(unittest.TestCase):
    def test_preserve_separators_in_tool_value(self):
        from wirevm.tools.quotation import restore
        self.assertEqual(restore('09:35.', ['09','35']), '09:35.')
        self.assertEqual(restore('$25.00.', ['25','00']), '$25.00.')
        self.assertEqual(restore('A, A–B.', ['A','A','B']), 'A, A–B.')
        self.assertEqual(restore('A / B.', ['A','/','B']), 'A / B.')

    def test_cannot_import_a_missing_word_digit_order_or_control(self):
        from wirevm.tools.quotation import restore
        for source,tokens in [('A, B.', ['B','A']), ('A, B.', ['A']), ('foo',['FOO']),
                              ('123.', ['1','3']), ('A\nB.', ['A','B']),
                              ('A.', ['A','A']), ('...', []), ('...',['.'])]:
            self.assertIsNone(restore(source,tokens))

    def test_requires_a_stable_reading_and_its_own_decoder(self):
        from wirevm.tools.quotation import QuotedValues
        t = 'My name is Nina.'
        surfaces = SimpleNamespace(reader=SimpleNamespace(read=lambda ts: [READ[t]]),
                                   renderer=lambda:SimpleNamespace(decode=lambda _:('Nina.', ['Nina'])),
                                   _realize=lambda *args: None)
        bot = SimpleNamespace(surfaces=surfaces)
        self.assertIsNone(QuotedValues(bot).get(t))
        surfaces.renderer=lambda:SimpleNamespace(decode=lambda _:('My name is Nina?',t[:-1].split()))
        self.assertEqual(QuotedValues(bot).get(t),dict(sop=READ[t],output=t))
        answers = iter([READ[t],READ[Q]])
        surfaces.reader.read=lambda ts:[next(answers)]
        self.assertIsNone(QuotedValues(bot).get(t))
