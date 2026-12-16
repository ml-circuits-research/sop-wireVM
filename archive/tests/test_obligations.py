"""Evidence review may abstain or name a role. Only observed values can be returned."""
from pathlib import Path
import unittest

import numpy as np

from wirevm.tools import discourse as m, obligations as o, trajectory as t


class ReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with np.load(Path(__file__).resolve().parents[1]/'models/toolVSS/obligations.npz',
                     allow_pickle=False) as weights:
            cls.check = o.EvidenceCheck(weights)

    def review(self, pairs, scores, required=('x',), optional=('y',)):
        c = m.Contract('s', 'm', required, optional, False, frozenset())
        links = tuple(m.Link(0, 's', '@call', k, v) for k,v in pairs)
        state = m.Position([m.Event(0,links), m.Event(1,())], t.vocabulary())
        return c, o.inspect(state, c, [0.,-1.,1.], scores)

    def test_incomplete_has_evidence_but_no_proposal(self):
        c, r = self.review([('y','a')], [3.])
        self.assertEqual(r.holes, ('x',))
        self.assertEqual(r.identified['y'].value, 'a')
        self.assertEqual(o.targets(r, c, (c.name, {'x':'b','y':'a'}, [])), (False, ('x',)))
        self.assertEqual(o.targets(r, c, None), (False, None))
        self.assertEqual(o.targets(r, c, (('s','other'), {'y':'a'}, [])), (False, None))
        self.assertIsNone(self.check.decide(r)['accepted'])

    def test_optional_omission_and_tie(self):
        pairs = [('x', 'a'), ('y','b'), ('y','c')]
        c, r = self.review(pairs, [1.,-1.,-1.])
        self.assertEqual(r.holes, ())
        self.assertEqual(o.targets(r,c,(c.name, {'x':'a'}, [])), (True, ()))
        self.assertEqual(o.targets(r,c,(c.name, {'x':'a','y':'c'}, [])), (False, ('y',)))
        _, tied = self.review(pairs, [1.,1.,1.])
        self.assertEqual(tied.holes, ('y',))
        self.assertEqual(self.check.decide(tied)['probability'], 0.)

    def test_opaque_names_and_values(self):
        _, a = self.review([('x','z'), ('y','z')], [1.,2.])
        _, b = self.review([('u','other'), ('v','other')], [1.,2.], ('u',), ('v',))
        self.assertEqual(a.evidence, b.evidence)
        self.assertEqual(a.features, b.features)
        self.assertEqual(self.check.decide(a)['probability'], self.check.decide(b)['probability'])
        _, c = self.review([('x','z'), ('y','q')], [1.,2.])
        self.assertNotEqual(a.features, c.features)

    def test_empty_contract_and_empty_batch(self):
        _, a = self.review([], [], (), ())
        self.assertEqual(self.check.batch([]), [])
        self.assertEqual(self.check.decide(a)['review'], ())
        self.assertEqual(a.product, a.motion)

    def test_stream_requires_a_prior_observation(self):
        class Selector:
            def reset(self):
                pass

            def advance(self, previous, reading, methods, anchor):
                return [0.,0.,1.] if anchor else None

        schema = [dict(service_name='s', intents=[dict(name='m', required_slots=['x'],
                       optional_slots=['y'], is_transactional=False, description='')])]
        raw = t.Session(schema, Selector(), lambda features:np.ones(len(features)), {})
        session = o.ReviewedSession(raw, self.check)
        msg = ('', None)
        self.assertIsNone(session.observe(msg))
        _, r = session.observe(msg, previous=(*msg, (('s','m'),{'x':'v'},[])))
        self.assertEqual(r['evidence']['x'].value, 'v')
        self.assertEqual(r['evidence']['x'].step, 1)
        with self.assertRaises(ValueError):
            session.observe(msg)
        session.reset()
        self.assertIsNone(session.observe(msg))


if __name__ == '__main__':
    unittest.main()
