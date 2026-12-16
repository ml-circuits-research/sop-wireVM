import unittest
import torch
from types import SimpleNamespace

from wirevm.tools.question_value import Opportunity, QuestionValue, movement, availability


class QuestionTests(unittest.TestCase):
    def test_disable_all_methods_of_one_service(self):
        methods = [SimpleNamespace(service=s) for s in ('a','a','b','c')]
        enabled = availability(methods,[set(),{'a'},{'b'}])
        rank = torch.tensor([[22.,21.,3.,2.]])
        when = torch.tensor([[4.,4.,-6.,-4.]])
        ids,prob,gap,entropy,ready = movement(rank,when,enabled)
        self.assertEqual(ids.tolist(),[[0,2,0]])
        self.assertGreater(ready[0,0],.9)
        self.assertLess(ready[0,1],.1)
        self.assertTrue((entropy>=0).all())
        self.assertTrue((gap>0).all())
        self.assertAlmostEqual(prob[0,1].item(),torch.sigmoid(torch.tensor(1.)).item())

    def test_no_implicit_access_to_disabled_methods(self):
        # Changing disabled scores has no effect on the distinct active alternatives.
        mask = torch.tensor([[False,True,True]])
        scores = torch.tensor([[100.,2.,1.]])
        baseline = movement(scores,scores,mask)
        scores[0,0] = -100.
        for x,y in zip(baseline,movement(scores,scores,mask),strict=True):
            torch.testing.assert_close(x,y)
        with self.assertRaises(ValueError):
            movement(scores,scores,torch.zeros_like(mask))

    def test_no_candidate_cannot_be_promoted(self):
        model = QuestionValue(3)
        for p in model.parameters():
            p.data.zero_()
        x = Opportunity(torch.tensor([0,1]),torch.tensor([-1,2]),torch.ones(2),torch.ones(2,3))
        self.assertEqual(model.retain(x).tolist(),[False,True])

    def test_tie_and_projection(self):
        scores = torch.tensor([[1.,1.,0.],[1.,2.,3.]])
        mask = torch.tensor([[True,True,True],[True,False,False]])
        _,_,gap,_,ready = movement(scores,scores,mask)
        self.assertEqual(gap[0,0],0.)
        self.assertEqual(gap[0,1],1.)
        torch.testing.assert_close(ready[:,0],(scores.softmax(-1)*scores.sigmoid()).sum(-1))
