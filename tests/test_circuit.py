import unittest
import numpy as np

try:
    import torch
except ImportError:
    torch=None


@unittest.skipUnless(torch,'needs PyTorch')
class TestWholeReply(unittest.TestCase):
    def test_one_point_for_multiple_parts_with_local_references(self):
        from wirevm.reply import ReplyFields, ReplyDecoder
        from wirevm.compose import materialize
        # Artificial type for exercising arbitrary schema support.
        spec=dict(many=True,required=True,kinds=['string'],options=[],targets=[])
        link=dict(many=True,required=False,kinds=['ref'],options=[],targets=['t'])
        schema={'types':{'t':{'slots':{'x':spec,'y':link}}}}
        enc=ReplyFields(4096,schema)
        dec=ReplyDecoder(enc,['one','two'])
        dec.context(['extra'])
        sops=['@w0 t x="one" x="two" y=$w1\n@w1 t x="extra"',
              '@w0 t x="two"\n@w1 t x="one" y=$w0','@w0 t x="two" x="two"']
        point=enc.reply(sops)
        self.assertEqual(point.shape,(4096,))
        self.assertFalse(np.allclose(point,enc.reply(sops[::-1])))
        self.assertEqual(dec.boundaries(point),[2,4,5])
        p=np.rint(point*24).clip(-127,127).astype(np.int8).astype('f')/24
        self.assertEqual([materialize(row) for row in dec.reply(p)],sops)
        self.assertEqual([materialize(row) for row in dec.reply(enc.reply(sops[2:]))],sops[2:])
        with self.assertRaises(ValueError):
            enc.reply([])

    def test_no_self_or_future_leakage(self):
        from wirevm.circuit import CircuitVSS
        torch.manual_seed(7)
        net=CircuitVSS(256,64,2,context=6).eval()
        x=torch.randn(2,5,256)
        x[1,:1]=x[0,:1]
        roles=torch.tensor([[False,True,False,True,False],[False,True,False,True,False]])
        pred,target=net.supervised(x,roles,roles.nonzero(as_tuple=True))
        self.assertEqual(tuple(pred.shape),(4,256))
        torch.testing.assert_close(target,x[roles])
        torch.testing.assert_close(pred[0],pred[2])
        torch.testing.assert_close(pred[[0,2]],net(x[:,:1],roles[:,:1]))
        self.assertGreater((pred[1]-pred[3]).norm().item(),.01)
        torch.testing.assert_close(pred.norm(dim=1),torch.full((4,),16.))
        with self.assertRaises(ValueError):
            net(torch.randn(1,6,256),torch.zeros(1,6,dtype=torch.bool))

    def test_denoiser_has_only_one_point_as_input(self):
        from wirevm.point_denoise import Denoise
        torch.manual_seed(91)
        net=Denoise(256,width=64)
        x=torch.randn(4,256)
        points=net(x)
        torch.testing.assert_close(points.norm(dim=1),torch.full((4,),16.))
        torch.testing.assert_close(net(x[:1]),points[:1],atol=1.e-5,rtol=1.e-5)
        for mode in ('gaussian','bundle'):
            net.zero_grad()
            loss=net.objective(x,mode)
            self.assertTrue(torch.isfinite(loss))
            loss.backward()
            self.assertTrue(all(t.grad is not None and torch.isfinite(t.grad).all() for t in net.parameters()))
        with self.assertRaises(ValueError):
            net.objective(x,'invalid')
