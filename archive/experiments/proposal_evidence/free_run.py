"""Freeze the two scores on an autonomous strict rollout through the first call."""
import json
import struct
import torch
from elicited import HERE,PLAN,cases,STORE,q,HEADER,SEEDS
from fit_readiness import heads,FIT

SEALED=HERE/'sealed.json'
KEYS=HEADER+('menu_bits','role_bits')


def bits(z):
    return struct.unpack('>I',struct.pack('>f',z))[0]


def value(n):
    return struct.unpack('>f',struct.pack('>I',n))[0]


def records(split):
    menu,roles=heads()
    for j,(row,x) in enumerate(cases(split)):
        if split=='soda':
            row=(str(j//len(SEEDS)),*row[1:])
        logits=(menu.score(x,blind=True),roles.score(x)) if x is not None else (0.,0.)
        packed=tuple(bits(z) for z in logits)
        assert all(z==value(n) for z,n in zip(logits,packed,strict=True))
        yield (*row,*packed)


def serialize(rows):
    return json.dumps(rows,separators=(',',':')).encode()


if __name__=='__main__':
    torch.set_num_threads(1)
    out=dict(design=PLAN,fit=q.sha(FIT.read_bytes()))
    for split in ('dev','test','soda'):
        rows=list(records(split))
        raw=serialize(rows)
        (STORE/(split+'.json')).write_bytes(raw)
        out[split]=dict(sha256=q.sha(raw),rows=len(rows))
        print(split,out[split],flush=True)
    SEALED.write_text(json.dumps(out,indent=2)+'\n')
