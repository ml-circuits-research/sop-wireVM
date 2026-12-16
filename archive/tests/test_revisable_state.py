"""Check retention, removal, revisions, chronology and the symmetries of the learned comparison."""
import unittest
import numpy as np

from wirevm.tools import discourse as m, trajectory as t, revisable_state as rs


class StateTest(unittest.TestCase):
    def setUp(self):
        self.c = m.Contract('s','op',('x',),('y',),False,frozenset())
        self.fixed = {'x':'a','y':'c'}
        before = tuple(m.Link(1,'s','@call',k,v) for k,v in self.fixed.items())
        self.state = m.Position([m.Event(1,before),m.Event(2,())],t.vocabulary())
        self.q = {'x':(-5.,[(-.2,2,0,1,'b'),(-2.,0,0,1,'b'),(-4.,0,3,4,'a')])}

    def grid(self):
        return rs.project(self.state,self.c,self.fixed,list(self.state.bindings(self.c)),[1.,2.],self.q)

    def test_repetition_and_conflict(self):
        g = self.grid()
        self.assertEqual([a.value for a in g['x']],[None,'a','b'])
        self.assertEqual(len(g['x'][1].typed),1)
        self.assertEqual(len(g['x'][1].quotes),1)
        self.assertEqual(len(g['x'][2].quotes),2)
        logits = {'x':[0,1,2],'y':[1,0]}
        free,ok = rs.decide(self.c,g,logits,{})
        locked,also = rs.decide(self.c,g,logits,self.fixed)
        self.assertTrue(ok and also)
        self.assertEqual({k:a.value for k,a in free.items()},{'x':'b'})
        self.assertEqual({k:a.value for k,a in locked.items()},self.fixed)
        self.assertFalse(rs.decide(self.c,g,{'x':[0,1,1],'y':[1,0]}, {})[1])

    def test_future_address_rejected(self):
        self.q['x'][1].append((-.02,4,0,1,'d'))
        with self.assertRaises(ValueError):
            self.grid()

    def test_equivariance_to_order_and_padding(self):
        import torch
        from wirevm.tools.revision_model import RevisionModel
        x = torch.randn(1,2,3,5)
        valid = torch.tensor([[[True,True,True],[True,True,False]]])
        model = RevisionModel(5).eval()
        with torch.no_grad():
            expected = model(x,valid)
            other = x.clone()
            other[~valid] = 500.
            torch.testing.assert_close(expected,model(other,valid))
            torch.testing.assert_close(expected,model(x.flip([1,2]),valid.flip([1,2])).flip([1,2]))


if __name__=='__main__':
    unittest.main()
