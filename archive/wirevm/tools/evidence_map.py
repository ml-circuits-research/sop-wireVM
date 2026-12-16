"""A causal neural readout of message locations. No word or slot-specific rules.

The question stream writes state at memory locations. Two paths communicate
between questions: a pooled evidence vector and a distribution over positions.
No previous target answer or annotated rationale enters either path.
"""
import math
import torch
from torch import nn
from torch.nn import functional as F
from .dialogue_space import BINS,ROLES,LINKS


def normalize(weights,mask):
    z=weights.float().masked_fill(~mask,-1e6)
    return (z.softmax(-1)*mask).to(weights.dtype)


class Locals(nn.Module):
    """One operation shared by every token in memory and in a question."""
    def __init__(self,width):
        super().__init__()
        self.combine=nn.Linear(3*width,width)
        self.norm=nn.LayerNorm(width)

    def forward(self,x,mask):
        # No wrapping at either end and no messages through padding.
        x=x*mask.unsqueeze(-1)
        xp=F.pad(x,(0,0,1,1))
        delta=self.combine(torch.cat([xp[...,:-2,:],x,xp[...,2:,:]],-1))
        return self.norm(x+F.gelu(delta))*mask.unsqueeze(-1)


class Observations(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.word=nn.Embedding(BINS,width,padding_idx=0)
        self.shape=nn.Embedding(33,width,padding_idx=0)
        self.role=nn.Embedding(ROLES,width,padding_idx=0)
        self.edge=nn.Embedding(ROLES,width,padding_idx=0)
        self.project=nn.Linear(width,width,bias=False)
        self.local=Locals(width)
        self.drop=nn.Dropout(.12)

    def forward(self,packed,structure):
        b,n,_=packed.shape
        word=self.word(packed[:,:,0])
        x=word+self.shape(packed[:,:,2])
        if structure:
            rel=packed[:,:,5::2]
            adj=packed[:,:,4::2].long()
            neighbors=word.gather(1,adj.reshape(b,-1,1).expand(-1,-1,word.shape[-1])).view(b,n,LINKS,-1)
            # A slot label controls what propagates along that observed edge.
            messages=neighbors*self.edge(rel)
            x=x+self.role(packed[:,:,3])+self.project(messages.sum(2))
        return self.local(self.drop(x),packed[:,:,0]!=0)


class Flow(nn.Module):
    """Learn directed transitions between two turns' evidence, with source addresses intact."""
    def __init__(self,width):
        super().__init__()
        self.local=Locals(width)
        self.salience=nn.Linear(width,1)
        self.links=nn.Linear(width,width*2,bias=False)
        self.offset=nn.Embedding(128,1)
        self.transport=nn.Linear(width*2+1,width)
        self.out=nn.Sequential(nn.LayerNorm(width),nn.Linear(width,2*width),nn.GELU(),
                               nn.Dropout(.08),nn.Linear(2*width,width))

    def forward(self,x,valid,query,history):
        b,t,n,d=x.shape
        x=self.local(x,valid)
        support=normalize(self.salience(x).squeeze(-1),valid)
        value=(support.unsqueeze(-1)*x).sum(2)
        # Every question can look at itself. Earlier turns exist only in the
        # causal models. All cross-turn edges are learned, including their lag.
        address,key=self.links(value+query).chunk(2,-1)
        index=torch.arange(t,device=x.device)
        lag=index[:,None]-index[None,:]
        permitted=(lag>=0) if history else (lag==0)
        scores=address@key.transpose(1,2)/math.sqrt(d)
        scores=scores+self.offset(lag.clamp(0,127)).squeeze(-1)
        link=normalize(scores,permitted)
        location=link@support
        message=(link@value).unsqueeze(2).expand(-1,-1,n,-1)
        log_mass=torch.log1p(location.float()*n).to(x.dtype)
        state=self.transport(torch.cat([x,message,log_mass.unsqueeze(-1)],-1))
        return x+self.out(state),support


class EvidenceMap(nn.Module):
    def __init__(self,width=64,depth=3):
        super().__init__()
        self.encoder=Observations(width)
        self.focus=nn.Linear(width,1)
        self.compare=nn.Linear(width,width,bias=False)
        self.match=nn.Parameter(torch.tensor(1.))
        self.initial=nn.Linear(4*width+2,width)
        self.steps=nn.ModuleList([Flow(width) for _ in range(depth)])
        self.endpoints=nn.Linear(width,2)
        self.action=nn.Sequential(nn.Linear(width*2,width),nn.GELU(),nn.Linear(width,5))

    def forward(self,memory,questions,history=True,structure=True):
        b,t,k,_=questions.shape
        n=memory.shape[1]
        x=self.encoder(memory,structure)
        q=self.encoder(questions.flatten(0,1),structure).reshape(b,t,k,-1)
        mask=questions[...,0]!=0
        valid=(memory[...,0]!=0).unsqueeze(1).expand(-1,t,-1)
        weights=normalize(self.focus(q).squeeze(-1),mask)
        query=(weights.unsqueeze(-1)*q).sum(2)
        # Identity is an observable edge, including when the literal has never
        # occurred during training. Its effect has to be learned.
        equality=memory[:,None,:,1,None]==questions[:,:,None,:,1]
        equal=equality.any(-1)&valid
        z=self.compare(x).unsqueeze(1)@q.transpose(-2,-1)/math.sqrt(x.shape[-1])
        aligned=normalize(z+self.match*equality.to(z.dtype),mask.unsqueeze(2))@q
        locations=x.unsqueeze(1).expand(-1,t,-1,-1)
        pooled=query.unsqueeze(2).expand(-1,-1,n,-1)
        rank=valid.cumsum(-1)/valid.sum(-1,keepdim=True).clamp(min=1)
        flags=torch.stack([equal,rank],-1).to(x.dtype)
        state=self.initial(torch.cat([locations,pooled,aligned,pooled*locations,flags],-1))
        supports=[]
        for layer in self.steps:
            state,attention=layer(state,valid,query,history)
            supports.append(attention.float())
        scores=self.endpoints(state).float().masked_fill(~valid.unsqueeze(-1),-1e6)
        memory_vector=(attention.unsqueeze(-1)*state).sum(2)
        kind=self.action(torch.cat([query,memory_vector],-1))
        return kind.float(),scores,torch.stack(supports)


def best_span(scores):
    """Highest-scoring start/end pair under the sole ordering constraint."""
    prefix,start=scores[...,0].cummax(-1)
    end=(prefix+scores[...,1]).argmax(-1,keepdim=True)
    return start.gather(-1,end).squeeze(-1),end.squeeze(-1)
