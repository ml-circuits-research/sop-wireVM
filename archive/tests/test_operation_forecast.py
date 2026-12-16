import tempfile
from pathlib import Path
import unittest

import torch

from wirevm.tools.destinations import WIDTH
from wirevm.tools.operation_forecast import OperationForecast


class TestOperationForecast(unittest.TestCase):
    def setUp(self):
        rng = torch.Generator().manual_seed(731)
        self.net = OperationForecast(7).eval()
        self.points = torch.randn((2,4,2*WIDTH),generator=rng)
        self.x = torch.randn((2,4,3,7),generator=rng)
        self.x[...,0] = 1
        self.mask = torch.ones((2,4,3),dtype=torch.bool)

    def test_prior_cannot_see_current_or_future(self):
        scores,prior,_ = self.net.step(self.points,self.x,self.mask)
        self.points[:,2:] *= -2
        self.x[:,2:] += 1
        self.mask[:,2:,0] = False
        other,forecast,_ = self.net.step(self.points,self.x,self.mask)
        torch.testing.assert_close(forecast[:,:3],prior[:,:3],rtol=0,atol=0)
        torch.testing.assert_close(other[:,:2],scores[:,:2],rtol=0,atol=0)
        self.assertFalse(torch.equal(other[:,2],scores[:,2]))
        self.assertFalse(torch.equal(forecast[:,3],prior[:,3]))

    def test_online_and_batch(self):
        self.mask[:,1,2] = False
        self.x[:,2,1,0] = 0
        for remembered in (True,False):
            self.net.memory = remembered
            scores,prior,_ = self.net.step(self.points,self.x,self.mask)
            self.assertTrue(torch.isneginf(scores[:,1,4]).all())
            self.assertTrue(torch.isneginf(scores[:,2,3]).all())
            state = None
            for t in range(4):
                logits,pred,state = self.net.step(self.points[:,t:t+1],self.x[:,t:t+1],self.mask[:,t:t+1],state)
                torch.testing.assert_close(logits,scores[:,t:t+1])
                torch.testing.assert_close(pred,prior[:,t:t+1])
            self.assertEqual(state is not None,remembered)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/'model.npz'
                self.net.save(path)
                restored = OperationForecast.load(path)
                self.assertEqual(remembered,restored.memory)
                torch.testing.assert_close(restored.step(self.points,self.x,self.mask)[0],scores)

    def test_padding_and_order(self):
        self.mask[:,3] = False
        score,prior,_ = self.net.step(self.points,self.x,self.mask)
        idx = [2,0,1]
        other,_,_ = self.net.step(self.points,self.x[:,:,idx],self.mask[:,:,idx])
        torch.testing.assert_close(score[:,:,[0,1,4,2,3]],other)
        y = torch.tensor([[2,1,0,-100],[1,0,4,-100]])
        loss = self.net.loss(score,prior,y,True)
        loss.backward()
        self.assertTrue(torch.isfinite(loss))
        self.assertTrue(all(torch.isfinite(p.grad).all() for p in self.net.parameters()))
