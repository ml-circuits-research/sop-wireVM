"""Independent checks of zero initialization, input/output gradients and index precision."""
import json
import torch
from train import init, inputs
from lexical import BASE, MAX_LITERALS
from prior import a
from panel import soda


def check():
    torch.set_num_threads(1)
    fixed, codec, nets, _ = init()
    reference, lex = nets['fixed'].eval(), nets['learned'].eval()
    ts = soda()[0][2][:4]
    def batch(c):
        return a.pack_batch(list(c.chunks(ts)))
    x = batch(codec)
    orig = batch(fixed)
    assert all(torch.equal(u,v) for u,v in zip(orig,inputs(x,'fixed'),strict=True))
    assert torch.equal(reference.encode(orig[0].float()),lex.encode(x[0].float()))
    assert torch.equal(fixed.book,lex.book(fixed.book))
    values = list(codec.vocab)
    for i in range(0,len(values),MAX_LITERALS):
        words = values[i:i+MAX_LITERALS]
        side = codec.point(codec.enc.atom('sidecar-check'),words)[BASE:].astype('e').astype('i')
        assert (side[::2]*512+side[1::2]).tolist() == list(range(i+1,i+1+len(words)))+[0]*(MAX_LITERALS-len(words))
    for learned_input in (True,False):
        lex.zero_grad(set_to_none=True)
        if learned_input:
            lex.encode(x[0].float())[0,-1,0].backward()
        else:
            lex.book(fixed.book)[-1,0].backward()
        assert lex.residual.grad.norm()>0 and torch.isfinite(lex.residual.grad).all()
    print('zero equivalence, lossless sidecar, both gradient paths verified',len(values))


if __name__=='__main__':
    check()
