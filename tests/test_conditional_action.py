from types import SimpleNamespace
import unittest

import numpy as np
import torch

from wirevm.tools.conditional_action import Alternatives, ConditionalAction, concrete_arms, selected
from wirevm.tools.destinations import WIDTH


class ConditionalActions(unittest.TestCase):
    def test_provenance_duplicates_and_illegal_assignments(self):
        a=SimpleNamespace(values={'k':'x'},complete=True)
        b=SimpleNamespace(values={'k':'y'},complete=True)
        c=SimpleNamespace(values={},complete=False)
        options=[Alternatives(a,b),Alternatives(a,a),Alternatives(c,b)]
        self.assertEqual([o.label({'k':'y'}) for o in options],[2,0,2])
        self.assertEqual(options[1].available,(True,False))
        self.assertIs(selected(options,2),a)
        self.assertIs(selected(options,3),b)
        self.assertIs(selected(options,7),b)
        for i in (-1,5,6,8):
            with self.assertRaises(ValueError):
                selected(options,i)
        for i in (0,1):
            self.assertIsNone(selected(options,i))

    def test_probability_mass_and_wait(self):
        log=torch.log
        route=log(torch.tensor([[.1,.05,.8,.05]]))
        conditional=log(torch.tensor([[[.1,.9,0.],[1.,0.,0.]]]))
        scores=ConditionalAction.combine(route,conditional)
        np.testing.assert_allclose(scores.exp().numpy(),[[.1,.18,.72,0.,0.,0.]],atol=1.e-6)
        self.assertEqual(concrete_arms(scores,torch.tensor([[False,True]])).tolist(),[[2,2]])
        self.assertEqual(concrete_arms(scores,torch.tensor([[True,False]])).tolist(),[[2,0]])
        tie=log(torch.tensor([[.1,.1,.4,.4]]))
        self.assertEqual(concrete_arms(tie,torch.tensor([[False]])).tolist(),[[1,0]])

    def test_when_neither_version_works_the_method_is_still_supervised(self):
        net=ConditionalAction(91,True)
        route=torch.zeros(1,3,requires_grad=True)
        versions=torch.zeros(1,1,3,requires_grad=True)
        loss=net.loss(route,versions,torch.tensor([[2,0]]))
        loss.backward()
        self.assertLess(route.grad[0,2],0.)
        self.assertLess(versions.grad[0,0,0],0.)
        self.assertGreater(versions.grad[0,0,1],0.)

    def test_padding_mask_controls_and_order(self):
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(9)
            points=torch.rand(2,2*WIDTH)
            features=torch.randn(2,3,91)
            features[:,:,-21:-19]=1
            features[:,1,-21:-19]=0
            mask=torch.tensor([[True,True,False],[True,True,True]])
            net=ConditionalAction(91,True).eval()
            net.prepare(features[mask])
            route,args=net(points,features,mask)
            self.assertTrue(torch.isfinite(route[:,3]).all())
            self.assertTrue(torch.isneginf(args[:,1,1:]).all())
            score=net.combine(route,args).exp()
            torch.testing.assert_close(score.sum(-1),torch.ones(2))
            self.assertEqual(float(score[0,-2:].detach().sum()),0.)
            perm=[2,0,1]
            other=net.combine(*net(points,features[:,perm],mask[:,perm])).exp()
            torch.testing.assert_close(score[:,:2],other[:,:2])
            torch.testing.assert_close(score[:,2:].view(2,3,2)[:,perm],other[:,2:].view(2,3,2))
            net.both=False
            route2,args2=net(points,features,mask)
            torch.testing.assert_close(route2,route)
            self.assertTrue(torch.isneginf(args2[...,2]).all())
            self.assertTrue(torch.isfinite(net.loss(route2,args2,torch.tensor([[2,2],[0,0]]))))

    def test_no_recorded_prompt_and_no_transaction_fallback(self):
        from wirevm.tools.conditional_action import current_options,propose
        with self.assertRaises(ValueError):
            current_options(None,[('a',None,None),('b',None,None),('c',None,None)],None,None,None,None,0)
        model=ConditionalAction(91,True)
        with torch.no_grad():
            for p in model.parameters():
                p.zero_()
            model.method[-1].bias.fill_(6.)
            model.arguments[-1].bias[1]=6.
        d=SimpleNamespace(values={'k':'x'},complete=True)
        menu=[Alternatives(d,d)]
        features=torch.zeros(1,1,91)
        features[0,0,-21]=1.
        point=torch.zeros(1,2*WIDTH)
        self.assertIs(propose(model,menu,point,features),d)
        features[0,0,4]=1.
        self.assertIsNone(propose(model,menu,point,features))
        self.assertIs(propose(model,menu,point,features,read_only=False),d)
