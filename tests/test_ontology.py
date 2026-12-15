"""No network or raw ontology required. The controlled sentences are cached rVSS readings."""
import os
from pathlib import Path
import unittest

from wirevm import reading
from wirevm.tools.ontology import NounGraph, Inference


class Graph(unittest.TestCase):
    def test_preserve_senses_and_distinguish_edge_types(self):
        g = NounGraph()
        self.assertEqual(len(g.labels), 82192)
        self.assertGreater(len(g.senses['bat']), 1)
        city, country = g.unique('Madrid'), g.unique('Spain')
        self.assertIn(country, g.links[city]['partOf'])
        self.assertNotIn(country, [w.get('parent') for w,_ in g.taxonomy([city])])
        self.assertEqual(g.unique('violin'), g.unique('violin'.upper()))


@unittest.skipUnless(os.environ.get('SOPWORLD_ROOT') and
                     Path(os.environ['SOPWORLD_ROOT'], 'src/index.mjs').is_file(), 'needs sopworld')
class InferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Inference()
        cls.reader = reading.Readings('rvss')

    @classmethod
    def tearDownClass(cls):
        cls.engine.engine.close()

    def ask(self, *texts, **kwargs):
        circuits = self.reader.read(texts)
        self.assertTrue(all(circuits))
        return self.engine.ask(circuits[:-1], circuits[-1], **kwargs)

    def test_inheritance_and_inverse(self):
        self.assertEqual(self.ask('Is a violin a musical instrument?')['status'], 'supported')
        self.assertEqual(self.ask('Is a musical instrument a violin?')['status'], 'unknown')
        self.assertEqual(self.ask('Is Madrid a national capital?')['status'], 'unknown')
        self.assertEqual(self.ask('Is Madrid a national capital?', named=['Madrid'])['status'], 'supported')
        r = self.ask('Rex is a poodle.', 'Is Rex a mammal?')
        self.assertEqual(r['status'], 'supported')
        self.assertEqual(r['proofs'][0]['via'], 'inherit')
        self.assertEqual(self.ask('Rex is a poodle.', 'Is Rex a mammal?', use_edges=False)['status'], 'unknown')

    def test_scope_and_conflict(self):
        q = 'Is Rex a mammal?'
        self.assertEqual(self.ask('Rex is not a poodle.', q)['status'], 'unknown')
        self.assertEqual(self.ask('Rex is a poodle.', 'Rex is not a mammal.', q)['status'], 'conflict')
        self.assertEqual(self.ask('Rex is a poodle.', 'No mammal is a reptile.',
                                  'Is Rex a reptile?')['status'], 'refuted')
        self.assertEqual(self.ask('Rex is a bat.', q)['status'], 'ambiguous')
        for t in ('Rex is probably a poodle.', 'I think Rex is a poodle.', 'Is Rex a poodle?',
                  'Rex is a poodle or a kitten.'):
            self.assertEqual(self.ask(t, q)['status'], 'unsupported', t)

    def test_local_universal_and_join(self):
        q = 'Does Rex need water?'
        facts = ['Rex is a poodle.', 'Every mammal needs water.']
        self.assertEqual(self.ask(*facts, q)['status'], 'supported')
        self.assertEqual(self.ask(facts[0], q)['status'], 'unknown')
        self.assertEqual(self.ask(*facts, 'Rex is not a mammal.', q)['status'], 'conflict')
        q = 'Who owns a mammal?'
        people = ['Mia owns Rex.', 'Dan owns Leo.']
        self.assertEqual(self.ask(*people, 'Rex is a poodle.', q)['bindings'], ['Mia'])
        self.assertEqual(self.ask(*people, 'Leo is a poodle.', q)['bindings'], ['Dan'])
        self.assertEqual(self.ask(*people, q)['bindings'], [])

    def test_refuse_forged_path(self):
        g = self.engine.nouns
        a, b = g.unique('poodle'), g.unique('mammal')
        edges = {w.get('parent'):proof for w,proof in g.taxonomy([a])}
        self.assertTrue(self.engine.verify_path((a,b),edges[b]))
        self.assertFalse(self.engine.verify_path((a,b),{'from':[a+'.to.'+b]}))
