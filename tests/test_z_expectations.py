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
