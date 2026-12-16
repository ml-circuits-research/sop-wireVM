import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import torch
from wirevm.tools.pending_fields import Remaining,Reply,alternatives,follow
from wirevm.tools.intervention import Act


class PendingFields(unittest.TestCase):
    def test_permuting_field_coordinates_keeps_the_choice_distribution(self):
        net=Remaining(6,2,True)
        x=torch.randn(1,3,6)
        length=torch.tensor([3])
        scores=net(x,length)[0]
        perm=net(x[:,[1,0,2]],length)[0]
        torch.testing.assert_close(perm,scores[[0,2,1,3,4,6,5,7]])
        self.assertTrue(torch.isneginf(scores[-1]))

    def test_padding_and_unobservable_change_have_no_effect(self):
        model=Remaining(6,2,False)
        x=torch.randn(1,3,6)
        y=x.clone()
        y[:,:,2:]=1.e3
        y[:,2]=1.e3
        length=torch.tensor([2])
        scores=model(x,length)
        torch.testing.assert_close(scores,model(y,length))
        self.assertTrue(torch.isneginf(scores[0,3:]).all())
        torch.testing.assert_close(scores[0,:3],model(x[:,:2],length)[0,:3])

    def test_monotone_contract_and_visibility(self):
        question=Act.ask('a',('x','y','z'))
        state=Reply(question,np.zeros((3,6),np.float32),2,5)
        self.assertIsNone(state.request(0))
        self.assertIsNone(state.request(7))
        self.assertEqual(state.request(5),Act.ask('a',('z','x')))
        with self.assertRaises(ValueError):
            state.request(8)
        m=[('before',None),('after',None)]
        with patch('wirevm.tools.pending_fields.observe',return_value=state):
            view=SimpleNamespace(observe=lambda *_:SimpleNamespace(choices=(state.request(1),)))
            self.assertEqual(alternatives(view,m,[question],{}),{})
            view=SimpleNamespace(observe=lambda *_:SimpleNamespace(choices=(state.request(5),)))
            self.assertEqual(alternatives(view,m,[question],{}),{'unassigned':state.request(5)})

    def test_no_change_before_a_reply_or_with_tied_scores(self):
        self.assertEqual(alternatives(None,[(None,None)],[],{}),{})
        with self.assertRaises(ValueError):
            alternatives(None,[],[Act.ask('a',('x',))],{})
        state=Reply(Act.ask('s',('x','y')),np.zeros((2,6),np.float32),2,1)
        model=Remaining(6,2,True)
        for p in model.parameters():
            torch.nn.init.zeros_(p)
        self.assertIsNone(follow([model],state))
