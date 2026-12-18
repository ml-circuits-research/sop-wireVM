"""Joint rank of a reference argument tuple under independent role logits."""
import heapq

def rank(slots,want,limit=8):
    """Slots contain sorted (score, pointer) entries. Use pointer order to resolve ties."""
    assert len(slots)==len(want) and all(slots)
    if not want:return 1
    if any(not any(x[1]==v for x in slot[:limit]) for slot,v in zip(slots,want)):return None
    # Truncate after every product. A discarded prefix cannot outrank the
    # retained prefixes when each is extended by the same suffix.
    beam=[(0.,())]
    for choices in slots:
        beam=heapq.nsmallest(limit,((a-score,prev+(pointer,)) for a,prev in beam
                                    for score,pointer in choices[:limit]))
    return next((i for i,(_,args) in enumerate(beam,1) if args==tuple(want)),None)

def shuffled_edges(edges,types,rows,prefix):
    """Cyclically permute destinations per decision and type, retaining each in-degree."""
    import numpy as np
    src,dst,role=edges
    width=types.shape[1]
    decision=dst//width
    assert np.array_equal(decision,src//width)
    assert (dst%width<prefix[decision]).all()
    cls=types[rows[decision],dst%width]
    order=np.lexsort((dst,cls,decision))
    starts=np.where(np.r_[True,(np.diff(cls[order])!=0)|(np.diff(decision[order])!=0)])[0]
    changed=dst.copy()
    if len(dst):
        for indices in np.split(order,starts[1:]):
            if len(indices)<2 or dst[indices[0]]==dst[indices[-1]]:continue
            a=dst[indices]
            _,counts=np.unique(a,return_counts=True)
            changed[indices]=np.roll(a,int(counts.max()))
    assert np.array_equal(changed//width,decision)
    assert np.array_equal(types[rows[decision],changed%width],cls)
    return np.stack([src,changed,role])
