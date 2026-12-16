"""Condition on whole earlier exchanges from other training examples, keeping target labels fixed."""
from collections import Counter
from hashlib import sha256
import numpy as np
import random

def prepend(sample,prefix):
    x,labels=sample
    n=len(prefix)
    shifted=[(pos+n,actions,[src+n if src>=0 else src for src in sources]) for pos,actions,sources in labels]
    return np.concatenate((prefix,x),axis=0),shifted


def extend(codec,pairs):
    rng=random.Random(413)
    eot=codec.control('end:turn').astype('float16')
    # End the donor's last completed assistant turn. No adjacent repeated sentinels in training.
    donors=[]
    for group in pairs:
        x=group[0][2][0][0]
        if len(x)<60:
            donors.append((group[0][0],np.vstack((x,eot))))
    counts=Counter()
    digest=sha256()
    out=[]
    for group in pairs:
        ids=[x[0] for x in group]
        capacity=88-max(len(x[2][0][0])+1 for x in group)
        donor=None
        if rng.random()<.75:
            for _ in range(15):
                uid,x=rng.choice(donors)
                if uid not in ids and len(x)<=capacity:
                    donor=x
                    digest.update((ids[0]+uid).encode())
                    break
        if donor is None:
            out.append(group)
        else:
            counts['prefixed_pairs']+=1
            counts['extra_context_positions']+=2*len(donor)
            out.append([(uid,stats,[prepend(samples[0],donor)]) for uid,stats,samples in group])
    return out,dict(counts,digest=digest.hexdigest())
