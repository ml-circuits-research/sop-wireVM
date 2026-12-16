"""E71 can rank a source and abstain, but cannot supply an answer."""
import unittest

import numpy as np

from wirevm.tools.brain_similarity import choose,combine,cutoff,lexical,unit


class BrainSimilarity(unittest.TestCase):
    def test_source_and_absence(self):
        row = dict(owner='user', field='city', positive=True)
        candidates = [(dict(row, owner='assistant'),1.), (dict(row, positive=False),.99), (row,.20)]
        def score(field,key,text):
            return text
        self.assertEqual(choose(('user','town'),candidates,score,.3),(None,'city',.2))
        self.assertEqual(choose(('user','town'),candidates,score,.2),(('user','city'),'city',.2))
        self.assertEqual(choose(None,candidates,score,.2),(None,None,None))
        self.assertEqual(choose(('user','town'),[],score,.2),(None,None,None))

    def test_tie_is_newest_positive_of_requested_owner(self):
        data = [(dict(owner='user',field=field,positive=True),.5) for field in ['dog','city']]
        self.assertEqual(choose(('user','pet'),data,lambda *args: .5,.1)[0],('user','dog'))

    def test_pooled_balanced_accuracy_strictest_tie(self):
        self.assertEqual(cutoff([[.8,.9],[.1,.2],[.2,.3]],[True,False,False]),.8)
        with self.assertRaises(ValueError):
            cutoff([[1.,0.]],[True])

    def test_complex_cosine_and_two_tracks(self):
        a = np.array([1+1j,-1+1j],np.complex64)
        b = np.array([1-1j,1j],np.complex64)
        expected = np.vdot(a,b).real / (np.linalg.norm(a)*np.linalg.norm(b))
        self.assertAlmostEqual(float(unit(a) @ unit(b)),float(expected),places=6)
        self.assertAlmostEqual(float(combine(unit(a),unit(b)) @ combine(unit(b),unit(b))),
                               float(.5*(expected+1)),places=6)
        with self.assertRaises(ValueError):
            unit(np.zeros(2,dtype=np.complex64))

    def test_bag_order_and_repetition(self):
        self.assertEqual(lexical(['a','b'],['B','A']),1)
        self.assertLess(lexical(['a','b','b'],['B','A']),1)
        self.assertEqual(lexical([],[]),0)
