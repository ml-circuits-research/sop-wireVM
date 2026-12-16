"""Estimate which parts of the last question still need a reply."""
from dataclasses import dataclass

import numpy as np
import torch
from torch import nn

from .destinations import terms
from .intervention import Act,Kind
from .joint_transition import bind
from .obligations import probabilities


@dataclass(frozen=True)
class FieldView:
    value: object
    witnesses: frozenset
    features: np.ndarray


def frame(view,history,contract,keys):
    """The same public contract anchors observations on both sides of the request."""
    policy=view.policy
    machine=policy.base.policy.dialogue.interpreter
    dec,logits=bind(policy,history,machine.context(history),contract,None)
    now=len(history)-1
    tokens=set(terms(history[-1][1])[0])
    out=[]
    for key in keys:
        name,about,groups,categorical=view.fields[contract.service,key]
        values=dec.projection.grid[key]
        p=probabilities(logits[key])
        value=dec.values.get(key)
        evidence=frozenset(cell.value for cell in values if cell.value is not None)
        active=[]
        typed=[]
        quoted=[]
        for i,cell in enumerate(values):
            if any(link.step==now for link in cell.typed):
                typed.append(i)
            if any(q[1]==now for q in cell.quotes):
                quoted.append(i)
            if cell.value is not None and (cell.typed or cell.quotes):
                active.append(i)
        sel=next((i for i,c in enumerate(values) if c.value==value),None)
        stats=[key in contract.required,categorical,len(groups),len(name&tokens),len(about&tokens),
               sum(bool(v) and v<=tokens for v in groups),len(tokens),len(values),
               value is not None,key in dec.extra,sel in typed,sel in quoted,
               p[0],p.max(),p[sel] if sel is not None else 0.,-(p@np.log(p.clip(1.e-30)))]
        for group in (active,typed,quoted):
            stats.extend((len(group),p[group].sum(),p[group].max(initial=0.)))
        out.append(FieldView(value,evidence,np.asarray(stats,np.float32)))
    return out


@dataclass(frozen=True)
class Reply:
    question: Act
    features: np.ndarray
    boundary: int
    absent: int

    def request(self,mask):
        limit=(1<<len(self.question.fields))-1
        if not 0<=mask<=limit:
            raise ValueError('field outside question')
        if mask in (0,limit):
            return None
        return Act.ask(self.question.service,[v for i,v in enumerate(self.question.fields) if mask&(1<<i)])


@torch.inference_mode()
def observe(view,messages,question):
    """Public observations up to and including an answer, no access to a destination."""
    if len(messages)<2 or question.kind!=Kind.REQUEST or len(question.fields)<2:
        raise ValueError('expected a reply to a joint question')
    history=[]
    for text,sop in messages:
        if history:
            history.append(('',None,None))
        history.append((text,sop,None))
    core=view.policy.base.policy
    rank,_=core.catalog_ratings(history)
    candidates=[c for c in core.catalog.methods if c.service==question.service and
                set(question.fields)<=set(c.required+c.optional)]
    if not candidates:
        raise ValueError('question outside catalog')
    contract=max(candidates,key=lambda c:float(rank[0,core.catalog.indices[c.name]]))
    previous=frame(view,history[:-2],contract,question.fields)
    current=frame(view,history,contract,question.fields)
    rows=[]
    absent=0
    for i,(old,new) in enumerate(zip(previous,current,strict=True)):
        if new.value is None:
            absent|=1<<i
        shift=(old.value!=new.value,new.value in old.witnesses,old.value in new.witnesses,
               len(new.witnesses-old.witnesses),len(old.witnesses-new.witnesses),
               len(old.witnesses&new.witnesses))
        rows.append((*new.features,*(new.features-old.features),*shift))
    return Reply(question,np.asarray(rows,np.float32),len(current[0].features),absent)


class Remaining(nn.Module):
    """Score every proper subset, sharing field weights and pooling without an order."""
    def __init__(self,width,boundary,change):
        super().__init__()
        self.register_buffer('center',torch.zeros(width))
        self.register_buffer('scale',torch.ones(width))
        self.register_buffer('visible',(torch.arange(width)<boundary)|change)
        self.local=nn.Sequential(nn.Linear(width,48),nn.SiLU(),nn.Linear(48,32),nn.SiLU())
        self.out=nn.Sequential(nn.Linear(66,32),nn.SiLU(),nn.Linear(32,1))

    @torch.no_grad()
    def prepare(self,x):
        x=x.asinh()
        self.center.copy_(x.mean(0))
        s=x.std(0,correction=0)
        self.scale.copy_(torch.where(s>1.e-5,s,1.))

    def forward(self,x,length):
        z=self.local(((x.asinh()-self.center)/self.scale).masked_fill(~self.visible,0.))
        mask=torch.arange(1<<x.shape[1],device=x.device)
        ix=torch.arange(x.shape[1],device=x.device)
        belongs=(mask[:,None]&(1<<ix))!=0
        valid=ix<length[:,None,None]
        def pool(selected):
            weights=(valid&selected).to(x.dtype)
            return torch.cat((weights@z,weights.sum(-1,keepdim=True)),dim=-1)
        scores=self.out(torch.cat((pool(belongs),pool(~belongs)),dim=-1)).squeeze(-1)
        return scores.masked_fill(mask>=((1<<length)-1)[:,None],-torch.inf)

    def save(self,path):
        np.savez_compressed(path,**{k:v.cpu().numpy() for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as data:
            model=cls(len(data['center']),0,False)
            model.load_state_dict({k:torch.from_numpy(data[k]) for k in data.files})
        return model.eval()


@torch.inference_mode()
def follow(models,reply):
    x=torch.from_numpy(reply.features)[None]
    length=torch.tensor([x.shape[1]])
    prob=torch.stack([net(x,length).softmax(1) for net in models]).mean(0)[0]
    if not prob.isfinite().all() or (prob==prob.max()).sum().item()!=1:
        return None
    return reply.request(int(prob.argmax()))


@torch.inference_mode()
def alternatives(view,messages,issued,models):
    """Return only follow-ups available under the current public menu."""
    if len(messages)!=len(issued)+1:
        raise ValueError('each question needs its own reply')
    if not issued or issued[-1].kind!=Kind.REQUEST or len(issued[-1].fields)<2:
        return {}
    reply=observe(view,messages,issued[-1])
    choices={'unassigned':reply.request(reply.absent)}
    choices.update((mode,follow(nets,reply)) for mode,nets in models.items())
    if not any(choices.values()):
        return {}
    allowed=set(view.observe(messages,issued).choices)
    return {k:a for k,a in choices.items() if a in allowed}
