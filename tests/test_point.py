import unittest
import torch
import numpy as np
from wirevm.point import PointVSA
from wirevm.assistant import DIM, ATOM_DIM
from wirevm.recent import choose
from experiments.e25_point.binding import Unbinding

class PointTest(unittest.TestCase):
    def test_causal_and_terminal(self):
        torch.manual_seed(33)
        net=PointVSA(64,2).eval()
        x=torch.randn(2,5,DIM+ATOM_DIM)
        h=net.project(net.encode(x)[:,2])
        x[:,3:]=torch.randn_like(x[:,3:])*5
        torch.testing.assert_close(net.project(net.encode(x)[:,2]),h)
        end=torch.randn(DIM+ATOM_DIM)
        prediction=net.project(net.encode(x)[[0,1],[2,4]])
        target=torch.stack((x[0,3,:DIM],end[:DIM]))
        expected=1-torch.cosine_similarity(prediction,target).mean()
        actual=net.objective(x,torch.arange(2),torch.tensor([2,4]),torch.tensor([False,True]),end)
        torch.testing.assert_close(actual,expected)
        self.assertEqual(tuple(net(x).shape),(2,DIM))

    def test_recent_order_and_thresholds(self):
        candidates=[(.01,'absent evidence'),(.10,'recent'),(.12,'earlier')]
        self.assertEqual(choose(candidates,.12,.08,.03),candidates[1])
        self.assertEqual(choose(candidates,.12,.08,.01),candidates[2])
        self.assertIsNone(choose(candidates,.12,.13,.12))
        self.assertIsNone(choose([],1.,0.,1.))

    def test_repeated_slots_different_literals(self):
        from wirevm.fields import Fields
        from types import SimpleNamespace
        schema={'types':{'t':{'slots':{'k':dict(many=True,required=False,kinds=['string'],options=[],targets=[])}}}}
        enc=Fields('wireVSS',DIM,schema)
        codec=SimpleNamespace(enc=enc,symbols=[('type','t'),('key','t','k'),('str','a'),('str','b'),('close',)])
        loss=Unbinding(codec,'cpu')
        actions=torch.tensor([[0,1,2,1,3,4,-1]])
        point=torch.tensor(np.array([enc.local('t',[('k','str','a'),('k','str','b')])]))
        self.assertLess(loss.loss(point,actions),loss.loss(point,torch.tensor([[0,1,3,1,2,4,-1]])))

    def test_domains(self):
        from experiments.e25_point.modules import select,sources
        full=sources()
        self.assertEqual(sum(x['target_wires'] for x in full.values()),1594773)
        subset,suffix=select(full,'memory,scale-soda-0000')
        self.assertEqual(set(subset),{'paired-recall','practice-values','scale-soda-0000'})
        self.assertEqual(suffix,select(full,'scale-soda-0000,memory')[1])
        self.assertRaises(ValueError,select,full,'invalid')

    def test_attention_history_is_causal(self):
        from wirevm.point import AttentionPoint
        net=AttentionPoint(64,1).eval()
        x=torch.randn(2,6,DIM+ATOM_DIM)
        h=net.encode(x)
        logits=net.attention(h)
        self.assertTrue(torch.isneginf(logits[:,2,4:]).all())
        predicted=net.points(x,h)[:,2]
        x[:,3:]=torch.randn_like(x[:,3:])*5
        torch.testing.assert_close(predicted,net.points(x,net.encode(x))[:,2])
        torch.testing.assert_close(predicted,net(x[:,:3]),atol=1e-5,rtol=1e-4)

    def test_rebinding_cannot_read_future(self):
        from wirevm.point import ReboundPoint
        net=ReboundPoint(64,1).eval()
        x=torch.randn(2,6,DIM+ATOM_DIM)
        prefix=net(x[:,:3])
        torch.testing.assert_close(prefix,net.points(x,net.encode(x))[:,2],atol=1e-5,rtol=1e-4)
        self.assertTrue(torch.isfinite(prefix).all())
