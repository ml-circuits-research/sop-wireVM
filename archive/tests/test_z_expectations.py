"""The resumed E54 projection uses stored spacy-direct readings from construction only."""
import gzip
import json
from pathlib import Path
from unittest import TestCase, skipUnless
from wirevm import parse
from wirevm.importers.wordnet import SOURCE
from wirevm.tools.expectations import project, indices, predict, rank_table, reply_evidence, literal


class ExpectationKeys(TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1]/'readings/e54-main-spacy-lg.jsonl.gz'
        with gzip.open(path,'rt') as f:
            cls.graphs = {r['text']: parse(r['sop']) for r in map(json.loads, f)}

    def test_fragment(self):
        self.assertEqual(project(self.graphs['Okay.']), ({}, 'social', None))
        self.assertEqual(project([]), ({}, 'unread', None))

    @skipUnless(SOURCE.exists(), 'projection with WordNet requires the pinned WordNet release')
    def test_matrix_predicate(self):
        for text,verb,route in [('I want to sign the contract.', 'want', 'main'),
                                ("I know, but I think it's fair.", 'know', 'tie'),
                                ('Let me talk to my lawyer and see what he thinks.', 'let', 'main')]:
            levels,selected,clause = project(self.graphs[text])
            self.assertEqual(route, selected)
            self.assertEqual(verb, levels['verb'][2])
            self.assertTrue(clause)

    def test_marginals_and_lexical_tie(self):
        query = {'exact': ('a',), 'verb': ('b',)}
        tier,event = indices(query)[1]
        rows = [dict(tier=tier,event=event,relation=r,tail=t,support=c)
                for r,t,c in [('b','aa',2),('b','cc',2),('a','bb',4),('c','aa',2)]]
        self.assertEqual(predict(rank_table(rows),query),('verb','a',('aa','bb','cc')))
        self.assertEqual(predict(rank_table(reversed(rows)),query),('verb','a',('aa','bb','cc')))
        self.assertEqual(predict({},query),('none','',()))
        with self.assertRaises(ValueError):
            rank_table([dict(rows[0],support=1)])

    def test_reply_is_independent_of_conversation_label(self):
        graph = self.graphs['Okay.']
        self.assertEqual(literal('Okay.'), 'okay.')
        self.assertEqual(reply_evidence(['Okay.'],[graph],{'okay': {'a'}}),('a','assigned'))
        self.assertEqual(reply_evidence(['Okay.'],[graph],{'okay': {'a','b'}}),(None,'ambiguous'))
        self.assertEqual(reply_evidence(['Okay.'],[graph],{}),(None,'no_match'))


class ExpectationRoute(TestCase):
    @classmethod
    def setUpClass(cls):
        import csv
        from wirevm.toolvss import ToolChat
        from wirevm.tools import expect
        cls.tool = expect
        cls.bot = ToolChat('models/toolVSS-e60.zip')
        with open('experiments/e54_expect/forms.csv') as f:
            cls.forms = list(csv.DictReader(f))

    def setUp(self):
        self.bot.reset()

    @skipUnless(SOURCE.exists(), 'event keys need WordNet')
    def test_reply_relation_and_consequence_are_separate(self):
        from wirevm.tools.expectations import Expectations
        graphs = self.bot.reader.read(['I see.'])
        levels = project(parse(graphs[0]))[0]
        tier, event = indices(levels)[0]
        pair = dict(tier=tier, event=event, relation='xReact', support=3, tail='happy')
        votes = dict(tier=tier, event=event, relation='xAttr', support=5, row='40')
        table = Expectations([pair], [votes])
        self.assertEqual(table.forecast(levels), (tier,'xAttr',tier,True))
        self.tool.install(self.bot, table, self.forms)
        vm = self.tool.branch(self.bot, graphs)
        a,b = [vm.wmem[k] for k in vm.proof['expectations']]
        self.assertEqual((a.get('relation'), a.get('row'), a.get('tail')), ('xAttr','expect-replies-v1/40',None))
        self.assertEqual((b.get('relation'), b.get('support'), b.get('tail')), ('xReact','3','happy'))
        self.assertTrue(vm.halted)
        self.tool.commit(self.bot, vm)
        self.assertFalse(any(w.type in ('dialog.record','dialog.expectation') for w in self.bot.history.values()))

    @skipUnless(SOURCE.exists(), 'event keys need WordNet')
    def test_reaction_requires_current_evidence_and_respects_session_limits(self):
        from wirevm.tools.expectations import Expectations
        graphs = self.bot.reader.read(['I see.'])
        levels = project(parse(graphs[0]))[0]
        tier, event = indices(levels)[-1]
        table = Expectations([dict(tier=tier,event=event,relation='xReact',tail='happy',support=3)], [])
        self.tool.install(self.bot, table, self.forms)
        vm = self.tool.branch(self.bot, graphs)
        self.assertIn('tool.ask-about-expected', [w.type for w in vm.trace])
        self.bot.kb['rules'] = ['questions']
        vm = self.tool.branch(self.bot, graphs)
        self.assertNotIn('?', self.tool.spoken(vm)[0])
        self.assertEqual(table.forecast({}), ('none','','none',False))
        self.assertEqual(table.forecast(levels), (tier,'xReact',tier,False))

    def test_fragment_and_missing_do_not_create_an_event(self):
        from wirevm.tools.expectations import Expectations
        self.tool.install(self.bot, Expectations([], []), self.forms)
        vm = self.tool.branch(self.bot, self.bot.reader.read(['Hi!']))
        self.assertIn('tool.social', [w.type for w in vm.trace])
        self.assertEqual(vm.proof['expectations'], [])
        vm = self.tool.branch(self.bot, [])
        self.assertIn('tool.clarify', [w.type for w in vm.trace])
        self.assertTrue(self.tool.spoken(vm)[0])
