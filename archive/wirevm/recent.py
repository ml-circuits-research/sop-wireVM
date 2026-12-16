"""Optional temporal preference for unbound literal fields. No reordering of references."""
import math
import numpy as np
from .compose import Compose
from .reply import ReplyDecoder
from .sop import STR

def choose(recent, best, minimum, gap):
    """Newest candidate clearing both absolute cosine and relative-to-best cutoffs."""
    lower=max(minimum,best-gap)
    return next(((score,value) for score,value in recent if score>=lower),None)

class Recent:
    def __init__(self,*args,policy=None,**kwargs):
        super().__init__(*args,**kwargs)
        self.policy=policy
        self.recent=()
        self.replacements=0

    def context(self,literals):
        ordered=list(literals)
        super().context(ordered)
        self.recent=tuple((v,self.enc.value_code(STR,v)) for v in dict.fromkeys(reversed(ordered)))

    def strings(self,queries,count=1):
        rows=super().strings(queries,count)
        if self.policy is None:return rows
        for i,(q,ranked) in enumerate(zip(queries,rows,strict=True)):
            scale=float(np.linalg.norm(q))*math.sqrt(self.enc.dim)
            if not scale or not ranked:continue
            recent=((float(q@a)/scale,v) for v,a in self.recent)
            hit=choose(recent,ranked[0][0]/scale,**self.policy)
            if hit is not None and hit[1]!=ranked[0][2]:
                self.replacements+=1
                # Keep the candidate's actual score for comparisons with legal non-text values.
                rows[i]=[(hit[0]*scale,STR,hit[1])]
        return rows

class RecentWire(Recent,Compose):
    pass

class RecentReply(Recent,ReplyDecoder):
    pass
