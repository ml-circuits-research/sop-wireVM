"""Observation effects in a ranker of unresolved coordinates."""
import unittest
import torch
from wirevm.tools.disclosure import Disclosure, WIDTH


class DisclosureTest(unittest.TestCase):
    def setUp(self):
        self.net = Disclosure().eval()
        gen = torch.Generator().manual_seed(912)
        self.args = [torch.rand(*s,generator=gen) for s in
                     ((2,3,2*WIDTH),(2,3,6),(2,),(2,3,2*WIDTH),(2,3,9))]

    def test_schedule_cannot_observe_the_history(self):
        other = list(self.args[:3])+[v.flip(0) for v in self.args[3:]]
        torch.testing.assert_close(self.net(*self.args,context=False),self.net(*other,context=False))

    def test_actions_can_be_enumerated_in_any_order_with_their_metadata(self):
        order = [2,0,1]
        roles,info,steps,history,links = self.args
        b = self.net(roles[:,order],info[:,order],steps,history,links[:,order],context=True)
        torch.testing.assert_close(b,self.net(*self.args,context=True)[:,order])

    def test_padding_and_ties_cannot_create_a_winner(self):
        scores = torch.zeros(4,3,2)
        scores[:,2,1] = 10
        valid = torch.tensor([[1,1,0],[1,0,0],[0,0,0],[1,1,1]],dtype=torch.bool)
        self.assertEqual(self.net.pick(scores,valid).tolist(),[-1,-1,-1,2])

    def test_loss_on_padding_and_no_positive(self):
        logits = torch.randn(2,3,2,requires_grad=True)
        labels = torch.zeros_like(logits)
        labels[0,0:2,1] = 1
        mask = torch.tensor([[1,1,0],[1,1,0]],dtype=torch.bool)
        self.net.objective(logits,mask,labels).backward()
        self.assertEqual(logits.grad[:,2].count_nonzero(),0)
        self.assertTrue(torch.isfinite(logits.grad).all())
