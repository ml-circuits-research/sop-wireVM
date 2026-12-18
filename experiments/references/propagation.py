"""Messages through SOP references. All tensors contain just the visible prefix."""
import torch

def propagate(original, graph, messages, passes):
    if passes not in (1,2):raise ValueError('Expected one or two graph passes')
    src,dest,role=graph
    base=original.flatten(0,1)
    state=base
    forward,inverse=messages(2*role),messages(2*role+1)
    for _ in range(passes):
        delta=torch.zeros_like(base)
        delta.index_add_(0,src,state[dest]*forward)
        delta.index_add_(0,dest,state[src]*inverse)
        # Preserve a single copy of the direct neighbours at depth two.
        # The same parameters are used in both synchronous passes.
        state=base+delta
    return state.view_as(original)
