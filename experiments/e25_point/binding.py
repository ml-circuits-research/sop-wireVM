"""Training-only discrimination between literal atoms present in the minibatch."""
import torch
from torch.nn import functional as F
import numpy as np
import math
from wirevm.assistant import DIM
from wirevm.sop import STR

class Unbinding:
    def __init__(self,codec,device):
        roles=np.zeros((len(codec.symbols),DIM),dtype='f')
        lexical=np.zeros(len(codec.symbols),dtype=bool)
        for i,s in enumerate(codec.symbols):
            if s[0]=='key':roles[i]=codec.enc.role(*s[1:])
            if s[0]==STR:
                roles[i]=codec.enc.value_code(*s)
                lexical[i]=True
        self.roles=torch.as_tensor(roles,device=device)
        self.lexical=torch.as_tensor(lexical,device=device)
        self.slots=torch.as_tensor(np.stack([codec.enc.atom('slot:'+str(i)) for i in range(32)]),device=device)
    def loss(self,point,actions):
        # One predicted point. Only the loss can observe the true keys and slot positions.
        ii,jj=torch.where(self.lexical[actions.clamp_min(0)] & (actions>=0))
        if not len(ii):return point.sum()*0
        candidates,labels=torch.unique(actions[ii,jj],return_inverse=True)
        q=point[ii]*self.roles[actions[ii,jj-1]]*self.slots[jj//2-1]
        logits=(q @ self.roles[candidates].T)/math.sqrt(DIM)
        return F.cross_entropy(logits,labels)
