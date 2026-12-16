import unittest

import numpy as np
import torch

from wirevm.tools.intervention import Act,Kind,Menu
from wirevm.tools.proposal_evidence import Readiness,consider


class ProposalEvidence(unittest.TestCase):
    def setUp(self):
        self.ask=Act.ask('active',['where'])
        self.own=[self.ask]
        self.menu=Menu((Act(Kind.STOP),self.ask,Act(Kind.OPERATION,'active','read'),
                        Act(Kind.OPERATION,'other','read'),Act(Kind.CONFIRM,'active','write',transactional=True),
                        Act(Kind.OPERATION,'active','write',transactional=True),
                        Act(Kind.OPERATION,'active','other')),np.zeros((7,3)),0)

    def test_no_override_of_opening_confirmation_question_write_or_other_service(self):
        self.assertEqual(consider(self.menu,[],[1,0,2,0,0,0,0]),(2,0))
        self.assertEqual(consider(self.menu,[self.menu.choices[4]],[1,0,2,0,0,0,0]),(2,0))
        for i in (1,3,4,5):
            scores=np.zeros(7)
            scores[i]=1
            self.assertEqual(consider(self.menu,self.own,scores),(i,0))

    def test_only_eligible_unique_read_survives(self):
        self.assertEqual(consider(self.menu,self.own,[8,1,2,6,5,4,0]),(0,2))
        self.assertEqual(consider(self.menu,self.own,[8,1,2,6,5,4,2]),(0,0))
        self.assertEqual(consider(self.menu,self.own,[0,1,7,6,5,4,2]),(2,2))
        with self.assertRaises(ValueError):
            consider(self.menu,self.own,[0,1,float('nan'),6,5,4,2])

    def test_role_order_padding_and_masked_control(self):
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(3)
            net=Readiness(6,4)
            x,y=torch.randn(2,6),torch.randn(2,3,4)
            mask=torch.tensor([[1,1,0],[1,1,1]],dtype=torch.bool)
            a,b=net(x,y,mask)
            order=[2,0,1]
            other,parts=net(x,y[:,order],mask[:,order])
            torch.testing.assert_close(a,other)
            torch.testing.assert_close(b[:,order],parts)
            y[0,2,:]+=120.
            torch.testing.assert_close(a,net(x,y,mask)[0])
            torch.testing.assert_close(net(x,y,mask,blind=True)[0],net(x,2*y+1,mask,blind=True)[0])
