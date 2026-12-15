import tempfile
import unittest
from pathlib import Path

import numpy as np
from wirevm.tools.ask_or_wait import Effects, Readout, probability


class AskOrWait(unittest.TestCase):
    def test_decision_needs_all_three_strict_comparisons(self):
        self.assertTrue(Effects(.51,.3,.29,.28).ask)
        self.assertFalse(Effects(.50,.3,.29,.28).ask)
        self.assertFalse(Effects(.51,.3,.30,.28).ask)
        self.assertFalse(Effects(.51,.3,.29,.30).ask)

    def test_balanced_prior_on_constant_features(self):
        x = np.ones((8,2))
        y = np.tile([1,1,0,0],(8,1))
        model = Readout.fit(x,y)
        np.testing.assert_allclose(model.predict(x[0]),np.array([8.5,8.5,.5,.5])/9,atol=1e-6)
        np.testing.assert_allclose(probability([2000,2000]),[.5,.5])

    def test_selection_and_reload(self):
        x = np.linspace(-1.,1.,40)[:,None]
        pos = x[:,0]>0
        model = Readout.fit(x,np.column_stack([pos,pos,~pos,~pos]))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'small.npz'
            model.save(path)
            other = Readout.load(path)
            for a in (-1.,1.):
                v = model.effects(([a],[5.,50.]))
                self.assertEqual(v,other.effects(([a],[-10.,0.])))
                self.assertEqual(v.ask,a>0)

    def test_reject_non_binary_or_non_finite(self):
        with self.assertRaises(ValueError):
            Readout.fit([[0]],[[0,1,.9,1]])
        with self.assertRaises(ValueError):
            Readout.fit([[np.inf]],[[0,1,1,1]])
