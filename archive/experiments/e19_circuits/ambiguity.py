"""Audit contradictory regression targets for identical histories. No inference uses this table."""
import json
from collections import Counter,defaultdict
from hashlib import sha256
import numpy as np
from cache import folder,root,social,write


def audit(dim):
    exposure=Counter()
    targets=defaultdict(Counter)
    for src in social:
        prefix=folder(dim)/src
        vectors=np.memmap(prefix.with_suffix('.bin'),dtype='i1',mode='r').reshape(-1,dim)
        digest=[sha256(v).digest() for v in vectors]
        with np.load(prefix.with_suffix('.npz')) as data:
            offsets,ids,roles=(data[k] for k in ('offsets','lookup','roles'))
        for i,j in zip(offsets,offsets[1:]):
            state=sha256()
            for role,idx in zip(roles[i:j],ids[i:j]):
                if role==1:
                    exposure[src]+=1
                    targets[state.digest()][digest[idx]]+=1
                state.update(bytes([int(role)])+digest[idx])
    total=sum(exposure.values())
    ambiguous=[v for v in targets.values() if len(v)>1]
    return dict(dim=dim,turns=total,histories=len(targets),
                multiple_targets=len(ambiguous),affected_turns=sum(v.total() for v in ambiguous),
                largest_target_set=max(map(len,targets.values())),
                best_deterministic_exact=sum(max(v.values()) for v in targets.values()),sources=exposure)

if __name__=='__main__':
    out=audit(8192)
    write(root/'ambiguity.json',out)
    print(out)
