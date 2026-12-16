from types import SimpleNamespace
import unittest

import numpy as np

from wirevm.tools.discourse import Contract
from wirevm.tools.intervention import Act, Kind, Menu
from wirevm.tools.remaining_questions import coordinates, frame


class RemainingQuestions(unittest.TestCase):
    def setUp(self):
        self.methods = (Contract('s','find',('a',),('b',),False,frozenset()),
                        Contract('s','check',('b',),(),False,frozenset()),
                        Contract('other','find',('b',),(),False,frozenset()))
        self.choices = (Act(Kind.STOP), Act.ask('s',['a']), Act.ask('s',['b']),
                        Act.ask('other',['b']), Act.ask('s',['b','a']),
                        Act.propose(self.methods[0],{'a':'x'}))
        ds = [SimpleNamespace(projection=SimpleNamespace(contract=c)) for c in self.methods]
        self.options = SimpleNamespace(decisions=ds,features=np.zeros((3,4)))

    def test_shared_question_preserves_distinct_method_possibilities(self):
        g = frame(self.options,Menu(self.choices,None,0),[])
        self.assertEqual(g.compatible.tolist(),[[0,0,0],[1,0,0],[1,1,0],[0,0,1],[1,0,0],[1,0,0]])
        self.assertEqual(g.requested[4].tolist(),[1,1,0])
        self.assertFalse(g.requested[5].any())
        self.assertEqual(g.singles.tolist(),[1,2,3])

    def test_reindexing_does_not_move_probability_between_fields(self):
        g = frame(self.options,Menu(self.choices,None,0),[])
        destination = np.array([.1,.2,.3,.4])
        need = np.array([.1,.9,.25])
        x = coordinates(g.compatible,g.requested,destination,need)
        y = coordinates(g.compatible[:,::-1],g.requested[:,::-1],destination[[0,3,2,1]],need[::-1])
        np.testing.assert_allclose(x,y,atol=1.e-6)
        np.testing.assert_allclose(x[:,5]+x[:,6],need.sum())
        self.assertAlmostEqual(x[2,2],.5)
        self.assertAlmostEqual(x[4,5],1.)
        self.assertAlmostEqual(x[4,6],.25)

    def test_forecast_is_recomputed_in_the_frame_of_the_actual_request(self):
        a = frame(self.options,Menu(self.choices,None,0),[self.choices[2]])
        b = frame(self.options,Menu(self.choices,None,0),[self.choices[3]])
        self.assertFalse(np.array_equal(a.method_features,b.method_features))
        self.assertEqual(a.method_features[1,-2],1)
        self.assertEqual(b.method_features[1,-2],0)
        self.assertTrue(np.array_equal(a.requested,b.requested))

    def test_no_method_or_outside_method_cannot_create_field_mass(self):
        z = coordinates(np.zeros((1,1),bool),np.zeros((1,0),bool),np.array([1.,0.]),np.array([]))
        np.testing.assert_array_equal(z[0,[2,5,6]],np.zeros(3))
        with self.assertRaises(ValueError):
            coordinates(np.zeros((1,1),bool),np.zeros((1,0),bool),np.array([1.]),np.array([]))
