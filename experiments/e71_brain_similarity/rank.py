"""Preserve frozen index IDs and drop missing points without discarding any test case."""
import numpy as np
import torch
from wirevm.tools.semantic import neighbors


def rank(bank, arm, inventory, queries, k):
    torch.set_float32_matmul_precision('highest')
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    index = np.stack([bank(arm,t) for t in inventory])
    points = np.stack([bank(arm,t) for t in queries])
    valid_index = np.flatnonzero(index.any(axis=1))
    valid_query = np.flatnonzero(points.any(axis=1))
    sizes = dict(device=device,entries=len(index),distinct_queries=len(set(queries)),
                 missing_index=len(index)-len(valid_index),missing_query=len(points)-len(valid_query),
                 index_bytes=int(index.nbytes),point_bytes=int(index[0].nbytes))
    ids = np.full((len(points),k),-1,dtype=int)
    scores = np.full(ids.shape,-1,dtype=np.float32)
    print(arm,sizes,flush=True)
    chosen, sim = neighbors(index[valid_index],points[valid_query],k,device=device)
    ids[valid_query] = valid_index[chosen]
    scores[valid_query] = sim
    return ids,scores,sizes
