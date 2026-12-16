"""A frame changes a hypothesis without mutating a public result."""
import unittest
import numpy as np
import torch
from wirevm.tools.result_focus import frame,frame_features,hypothesis,Focus


class FocusTest(unittest.TestCase):
    def setUp(self):
        self.rows=[{'item':'a','room':'x'},{'item':'b','room':'x'}]
        self.history=[('',None,None),('',None,(('s','m'),{},self.rows)),('',None,None)]

    def test_hypothesis_is_local(self):
        i,r,_=frame(self.history)
        self.assertEqual(i,1)
        proposed=hypothesis(self.history,i,r[1])
        self.assertEqual(proposed[1][2][2],[r[1]])
        self.assertEqual(len(self.history[1][2][2]),2)
        with self.assertRaises(ValueError):
            hypothesis(self.history,i,{'item':'c'})
        tail=[('',None,(('s','m'),{},[])),('',None,None)]
        self.assertIsNone(frame(self.history+tail))

    def test_permutation_control(self):
        model=Focus(55).eval()
        x,m=frame_features(self.rows,{},[],[('b',)])
        y,_=frame_features(self.rows[::-1],{},[],[('b',)])
        self.assertTrue(m)
        np.testing.assert_array_equal(x[:,:-3],y[::-1,:-3])
        model.prepare(torch.from_numpy(x),False)
        with torch.no_grad():
            a,b=(model(torch.from_numpy(v)) for v in (x,y))
            torch.testing.assert_close(a,b.flip(0))
        z,_=frame_features(self.rows,{},[],[])
        self.assertEqual(model.pick(z),-1)

    def test_a_constant_column_is_not_discriminating(self):
        _,literal=frame_features(self.rows,{},[],[('x',)])
        self.assertFalse(literal)
