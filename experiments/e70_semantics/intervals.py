"""Paired resampling of whole clusters, keeping paired outcomes and the multiplicity of each cluster."""
from collections import Counter, defaultdict
import numpy as np


def compare(records, seed):
    groups = defaultdict(lambda:[0,0,0])
    wins = losses = 0
    for cluster, original, dense in records:
        v = groups[cluster]
        v[0] += 1
        v[1] += int(original)
        v[2] += int(dense)
        wins += int(dense and not original)
        losses += int(original and not dense)
    counts = Counter(tuple(row) for row in groups.values())
    keys = sorted(counts)
    values = np.array(keys,dtype=np.int64)
    freq = np.array([counts[k] for k in keys])
    n = len(groups)
    assert sum(freq) == n and n
    total = freq @ values
    rng = np.random.default_rng(seed)
    sampled = rng.multinomial(n,freq/n,size=20000) @ values
    report = dict(draws=len(sampled),seed=seed,clusters=n,examples=int(total[0]),
                  original_only=losses,vector_only=wins)
    for label, weight in [('original',[0,1,0]),('vector',[0,0,1]),('delta',[0,-1,1])]:
        result = total @ weight
        rates = 100*(sampled @ weight)/sampled[:,0]
        report[label] = dict(count=int(result),points=float(100*result/total[0]),
                             ci95=np.percentile(rates,[2.5,97.5]).tolist())
    return report
