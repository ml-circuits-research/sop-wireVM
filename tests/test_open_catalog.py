"""The identity of a goal must come from observations, independent of catalog ordering."""
import unittest

import torch

from wirevm.tools.catalog_model import CatalogModel
from wirevm.tools.open_catalog import WIDTH


class OpenCatalog(unittest.TestCase):
    def setUp(self):
        generator = torch.Generator().manual_seed(619)
        self.net = CatalogModel().eval()
        self.series = torch.tensor([[[0,1,0],[2,3,0],[4,5,1]]])
        self.data = [torch.rand(*shape,generator=generator) for shape in
                     ((6,2*WIDTH),(6,4,7),(4,2*WIDTH),(5,4,8))]

    def test_unseen_suffix_has_no_effect(self):
        rank,when = self.net(self.series,*self.data)
        a,b = self.net(self.series[:,:2],*self.data)
        torch.testing.assert_close(a,rank[:,:2])
        torch.testing.assert_close(b,when[:,:2])

    def test_method_permutation(self):
        rank,when = self.net(self.series,*self.data)
        obs,hits,desc,links = self.data
        order = torch.tensor([2,3,0,1])
        rows = torch.cat((torch.zeros(1,dtype=torch.long),order+1))
        renumbered = self.series.clone()
        renumbered[:,:,2] = rows.argsort()[self.series[:,:,2]]
        a,b = self.net(renumbered,obs,hits[:,order],desc[order],links[rows][:,order])
        torch.testing.assert_close(a,rank[:,:,order])
        torch.testing.assert_close(b,when)

    def test_tie_abstains(self):
        rank = torch.tensor([[[0.,1.,1.],[1.,2.,0.],[1.,2.,0.]]])
        choice,act = self.net.choose(rank,torch.tensor([[1.,.49,.5]]))
        self.assertEqual(choice.tolist(),[[-1,1,1]])
        self.assertEqual(act.tolist(),[[False,False,True]])

    def test_supervision_only_changes_for_an_earlier_known_destination(self):
        rank = torch.tensor([[[1.,0.],[2.,1.],[0.,1.],[2.,0.]]],requires_grad=True)
        when = torch.full((1,4),.4,requires_grad=True)
        target = torch.tensor([[[0,1],[1,1],[0,-100],[-100,-100]]])
        control = torch.autograd.grad(self.net.loss(rank,when,target,False),(rank,when))
        early = torch.autograd.grad(self.net.loss(rank,when,target,True),(rank,when))
        torch.testing.assert_close(early[1],control[1])
        self.assertEqual(control[0][0,0].count_nonzero(),0)
        self.assertGreater(early[0][0,0].count_nonzero(),0)
        self.assertEqual(early[0][0,2:].count_nonzero(),0)
        self.assertEqual(early[1][0,3].item(),0)
