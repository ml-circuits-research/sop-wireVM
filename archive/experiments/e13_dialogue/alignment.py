"""An auxiliary in-batch response loss over lexical VSA bundles, used only while training."""
import torch
from torch.nn import functional as F
from wirevm import assistant


def targets(batch,codec):
    x,rows,cols,actions,_=batch
    starts=torch.tensor(codec.control('role:assistant'),dtype=x.dtype)
    # Only complete, supervised replies. A window can start inside an assistant turn.
    begin=(x[rows,cols,:16]==starts[:16]).all(dim=1)
    ends=actions[:,0]==codec.ids[assistant.TURN]
    ii=begin.nonzero(as_tuple=True)[0]
    jj=ends.nonzero(as_tuple=True)[0]
    if not len(ii) or not len(jj):
        return rows[:0],cols[:0],x[0,:0,-assistant.ATOM_DIM:]
    end_for=jj[torch.searchsorted(jj,ii).clamp_max(len(jj)-1)]
    ok=(rows[ii]==rows[end_for])&(end_for>ii)
    r,a,b=rows[ii[ok]],cols[ii[ok]],cols[end_for[ok]]
    assert (x[r,a]==starts).all()
    # End of sentence has an empty lexical channel. Skip single-wire literal exercises.
    keep=b-a>2
    r,a,b=r[keep],a[keep],b[keep]
    sums=x[:,:,-assistant.ATOM_DIM:].float().cumsum(1)
    return r,a,F.normalize(sums[r,b]-sums[r,a])


class Aligned(assistant.Assistant):
    def encode(self,points):
        h=super().encode(points)
        self.states=h
        return h

    def objective(self,batch,book):
        loss=super().objective(batch[:5],book)
        rows,cols,targets=batch[5:]
        h=self.states
        del self.states
        if len(rows)<2:return loss
        # The hidden state at the role boundary only sees the prefix. Future points supply labels.
        context=F.normalize(h[rows,cols].float())
        logits=(context @ targets.T)*12
        return loss+.05*F.cross_entropy(logits,torch.arange(len(rows),device=rows.device))
