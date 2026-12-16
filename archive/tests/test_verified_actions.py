"""Decision boundary tests that need no private episodes or fresh readings."""
from types import SimpleNamespace
import unittest
import numpy as np
import torch

from wirevm.tools.verified_actions import Effects, Choice, with_contracts


class VerifiedActions(unittest.TestCase):
    def test_cannot_issue_both_or_guess_from_no_menu(self):
        read=Choice(('svc','read'),'',(('role','value'),))
        ask=Choice(('svc','read'),'role',())
        self.assertEqual(read.action(),((('svc','read'),{'role':'value'}),None))
        self.assertIsNone(ask.action()[0])
        self.assertEqual(tuple(ask.action()[1].fields),('role',))
        actor=Effects(2)
        for param in actor.parameters():
            torch.nn.init.zeros_(param)
        self.assertEqual(actor.decide([],np.empty((0,2),np.float32)),(None,()))
        self.assertEqual(actor.decide([read],np.zeros((1,2),np.float32)),(None,(.5,)))

    def test_contract_control_changes_only_direct_evidence(self):
        options=[Choice(('x','a'),'key',()),Choice(('y','b'),'key',())]
        x=np.array([[1],[2]],np.float32)
        catalog=SimpleNamespace(indices={c.method:i for i,c in enumerate(options)},
                                encode=lambda _: (None, x))
        seen=[('customer',None)]
        raw=with_contracts(catalog,seen,options,x)
        control=with_contracts(catalog,seen,options,x,remap={0:1,1:0})
        np.testing.assert_array_equal(x,control[:,:1])
        np.testing.assert_array_equal(raw[::-1,1:],control[:,1:])
        np.testing.assert_array_equal(raw,with_contracts(catalog,seen*2,options,x))
