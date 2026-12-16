from pathlib import Path
import tempfile
import unittest

import numpy as np
import torch

from wirevm.tools.argument_sources import Decision
from wirevm.tools.discourse import contracts
from wirevm.tools.joint_transition import Options, TransitionScorer, transitions
from wirevm.tools.projected_turn import Projection


class JointTransitionTests(unittest.TestCase):
    def setUp(self):
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(77)
            self.x = torch.randn((3,5,8))
            self.x[:,:,0] = torch.tensor([1,0,1,0,1.])
            self.mask = torch.tensor([[1,1,1,0,0],[1,1,1,1,0],[1,1,1,1,1]],dtype=torch.bool)
            self.net = TransitionScorer(8).eval()
            self.net.prepare(self.x[self.mask],4)

    def test_control_cannot_read_support(self):
        changed = self.x.clone()
        changed[:,:,4:] += 100.
        self.assertTrue(torch.equal(self.net(self.x,self.mask),self.net(changed,self.mask)))

    def test_only_complete_real_proposals(self):
        scores = self.net(self.x,self.mask)
        self.assertTrue(torch.isfinite(scores[:,:2]).all())
        self.assertTrue(torch.equal(torch.isfinite(scores[:,2:]),self.mask & self.x[:,:,0].bool()))
        x = self.x.clone()
        x[:,:,0] = 0.
        self.assertTrue((self.net.choose(self.net(x,self.mask))<2).all())
        self.assertEqual(self.net.choose(torch.tensor([[0.,0.,3.,3.]])).item(),1)

    def test_permutation_and_padding(self):
        scores = self.net(self.x,self.mask)
        perm = [3,2,4,0,1]
        changed = self.x.clone()
        changed[~self.mask] = 200.
        other = self.net(changed[:,perm],self.mask[:,perm])
        torch.testing.assert_close(other[:,:2],scores[:,:2])
        torch.testing.assert_close(other[:,2:],scores[:,2:][:,perm])

    def test_save_and_recover_decisions(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'joint.npz'
            self.net.save(path)
            saved = TransitionScorer.load(path)
            self.assertTrue(torch.equal(self.net(self.x,self.mask),saved(self.x,self.mask)))

    def test_no_future_call_and_no_execution_of_missing_roles(self):
        with self.assertRaises(ValueError):
            transitions(None,[('',None,(('s','m'),{},[]))])
        schema = [dict(service_name='s',intents=[dict(name='m',description='',is_transactional=False,
                       required_slots=['x'],optional_slots={})],slots=[])]
        c, = contracts(schema)
        d = Decision(Projection(None,c),{})
        opts = Options((d,),np.zeros((1,1)),1,-1,0)
        self.assertIsNone(opts.action(0))
        self.assertIsNone(opts.action(1))
        for j in [-1,2,3]:
            with self.assertRaises(ValueError):
                opts.action(j)
