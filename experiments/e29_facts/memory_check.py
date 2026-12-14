"""Verify input identity and output gradients using real cache windows before training."""
from learn import a,torch,memory,point_cache,base
import numpy as np
torch.set_num_threads(1)
torch.manual_seed(719)
assert a.DEVICE=='cpu'
path=base/'e29/combined/cache/paired-recall.vsa'
with path.open('rb') as s:expected=next(point_cache.unpack(s))
with path.open('rb') as s:actual=next(memory.windows(s,path.parent))
for (x,y),(u,v) in zip(expected,actual,strict=True):
    assert y==v and np.array_equal(x,np.asarray(u))
first=a.pack_batch(expected[:4])
second=a.pack_batch(actual[:4])
assert all(torch.equal(x,y) for x,y in zip(first,second))
net=a.Assistant(pure=True,dropout=0.)
book=torch.randn(1+int(first[3].max()),a.ATOM_DIM)
loss=net.objective(first,book)
loss.backward()
grad=[p.grad.clone() if p.grad is not None else None for p in net.parameters()]
net.zero_grad(set_to_none=True)
cost=memory.objective(net,second,book,limit=11)
cost.backward()
torch.testing.assert_close(cost,loss)
for p,g in zip(net.parameters(),grad):torch.testing.assert_close(p.grad,g,atol=1e-5,rtol=1e-4)
print('windows',len(actual),'actions',int((first[3]>=0).sum()),'loss',loss.item(),cost.item(),flush=True)
