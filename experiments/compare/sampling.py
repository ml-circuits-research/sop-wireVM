"""Repeat rows according to their module's development prevalence. Never resample dev."""
import numpy as np

def indices(module,weights,dev,valid,epoch):
    if valid:return np.flatnonzero(dev)
    rng=np.random.default_rng(430+epoch)
    selected=[]
    for k,w in enumerate(weights):
        base=np.flatnonzero((module==k)&~dev)
        repeats,extra=divmod(round(len(base)*w),len(base))
        selected.extend([base]*repeats)
        if extra:selected.append(rng.choice(base,extra,replace=False))
    return np.concatenate(selected)
