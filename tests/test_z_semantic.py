from unittest import TestCase

import numpy as np

from wirevm.tools.semantic import closest_field, fixed_neighbors, neighbors


class SemanticRetrieval(TestCase):
    def test_owner_polarity_and_unread(self):
        query = np.array([1.,0.])
        records = [({'field':field,'owner':owner,'positive':ok},np.array([score,0.]))
                   for field,owner,ok,score in [('a','assistant',True,1.),('b','user',False,.99),
                                                ('c','user',True,.8),('d','user',True,.7)]]
        self.assertEqual(closest_field(('user','q'),query,records), ('user','c'))
        self.assertEqual(closest_field(('user','q'),query,records[:2]), ('user','q'))
        self.assertIsNone(closest_field(None,query,records))

    def test_stable_cosine_ties_across_blocks(self):
        points = np.array([[1.,0.],[0.,1.],[1.,0.],[-1.,0.]],dtype='f')
        ids, values = neighbors(points,points[:2],3,batch=1)
        self.assertEqual(ids.tolist(),[[0,2,1],[1,0,2]])
        self.assertEqual(values.tolist(),[[1.,1.,0.],[1.,0.,0.]])
        best, scores = fixed_neighbors(ids[0],values[0])(None,None,3)
        self.assertEqual(best.tolist(),[0,2])
        self.assertEqual(scores.tolist(),[1.,1.])

    def test_session_bootstrap_keeps_pairs(self):
        from experiments.e70_semantics.intervals import compare
        result = compare([('a',1,0),('a',0,1),('b',1,1)],70001)
        self.assertEqual(result['clusters'],2)
        self.assertEqual(result['examples'],3)
        self.assertEqual(result['delta']['ci95'],[0.,0.])
