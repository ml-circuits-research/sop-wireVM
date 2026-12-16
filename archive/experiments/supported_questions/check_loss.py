"""Check the mass objective and the gradient independently of training."""
import torch
from learn_sets import loss

if __name__=='__main__':
    torch.manual_seed(731)
    x=torch.randn(64,43,dtype=torch.float64,requires_grad=True)
    valid=torch.arange(43)[None] <= torch.arange(64)[:,None]%43
    logits=x.masked_fill(~valid,-torch.inf)
    y=torch.zeros(64,dtype=torch.long)
    pos=torch.zeros_like(valid)
    pos[:,0]=True

    def compare(a,b):
        torch.testing.assert_close(a,b)
        grads=[torch.autograd.grad(z,x,retain_graph=True)[0] for z in (a,b)]
        torch.testing.assert_close(*grads)

    compare(loss(logits,y,pos),torch.nn.functional.cross_entropy(logits,y))
    pos|=(torch.rand_like(x)>.6)&valid
    expected=-(logits.softmax(-1)*pos).sum(1).log().mean()
    compare(loss(logits,y,pos),expected)
    compare(loss(logits,pos.long().argmax(1),pos),loss(logits,(pos*torch.arange(43)).argmax(1),pos))
    compare(loss(logits,y,valid),x.sum()*0)
    print('verified singleton, total probability, representative invariance and all-accepted gradients')
