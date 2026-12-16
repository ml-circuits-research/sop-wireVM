import math
import unittest
import numpy as np
import torch

from wirevm.tools.intervention import Act,Kind,Menu
from wirevm.tools.question_coordinates import field_links,public_requests,loss,QuestionScorer,request_index
from wirevm.tools.destinations import WIDTH


class QuestionCoordinates(unittest.TestCase):
    def setUp(self):
        self.options=(Act(Kind.STOP),Act.ask('a',('x','y')),Act.ask('a',('x',)),
                      Act.ask('b',('x',)),Act.ask('a',('y',)))
        self.links=field_links(self.options,self.options[1],3)

    def test_service_and_field_are_one_coordinate(self):
        self.assertEqual(self.links.tolist(),[[0,0,0],[1,1,0],[1,0,0],[0,0,0],[0,1,0]])
        with self.assertRaises(ValueError):
            field_links(self.options,Act.ask('b',('y',)),3)

    def test_loss_credits_each_field_once_and_keeps_exact_objective(self):
        logits=torch.zeros((2,5),requires_grad=True)
        links=torch.tensor(np.stack((self.links,np.zeros_like(self.links))),dtype=torch.bool)
        y=torch.tensor([1,0])
        total=loss(logits,y,links)
        self.assertAlmostEqual(total.item(),math.log(5)+math.log(5/2)/2,places=6)
        total.backward()
        self.assertTrue(torch.isfinite(logits.grad).all())
        self.assertLess(logits.grad[0,2],logits.grad[0,3])
        self.assertAlmostEqual(loss(logits,y).item(),math.log(5),places=6)

    def test_no_question_or_nonrequest_on_tie(self):
        net=QuestionScorer(4)
        for p in net.parameters():
            torch.nn.init.zeros_(p)
        menu=Menu(self.options+(Act(Kind.CONFIRM),Act(Kind.OPERATION)),np.zeros((7,4),np.float32),4)
        self.assertEqual(public_requests(menu),list(range(5)))
        self.assertEqual(request_index([net],np.zeros(2*WIDTH,np.float32),menu),0)
        none=Menu(menu.choices[:1],menu.features[:1],4)
        self.assertEqual(request_index([net],np.zeros(2*WIDTH,np.float32),none),0)

    def test_padding_does_not_change_the_result(self):
        model=QuestionScorer(4)
        x=torch.randn(1,3,4)
        p=torch.randn(1,2*WIDTH)
        a=model(p,x,torch.tensor([[True,True,False]]))
        b=model(p,x[:,:2],torch.ones((1,2),dtype=torch.bool))
        torch.testing.assert_close(a[:,:2],b)
        self.assertTrue(torch.isneginf(a[0,2]))
