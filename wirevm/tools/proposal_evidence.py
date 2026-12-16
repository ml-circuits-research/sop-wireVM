"""Estimate readiness for a read from evidence available after asking a question."""
from dataclasses import dataclass

import numpy as np
import torch

from .answer_interpretation import proposals,Channel
from .discourse import surface,words
from .intervention import Kind
from .obligations import probabilities
from .reply_binding import field_observations
from .result_focus import speech


def consider(menu,actions,scores):
    """Return the agent's choice and the one eligible read, if any."""
    scores=np.asarray(scores)
    if scores.shape!=(len(menu.choices),) or not np.isfinite(scores).all():
        raise ValueError('one finite score per action required')
    def winner(options):
        if not options:
            return 0
        peaks=np.flatnonzero(scores[options]==scores[options].max())
        return int(options[peaks.item()]) if len(peaks)==1 else 0
    pick=winner(list(range(len(menu.choices))))
    if not actions or any(a.kind!=Kind.REQUEST for a in actions):
        return pick,0
    services={a.service for a in actions}
    eligible=[i for i,a in enumerate(menu.choices)
              if a.kind==Kind.OPERATION and not a.transactional and a.service in services]
    if pick:
        return pick,pick if pick in eligible else 0
    return 0,winner(eligible)


@dataclass(frozen=True)
class Evidence:
    context: np.ndarray
    roles: np.ndarray
    keys: tuple


@torch.inference_mode()
def describe(observer,history,own,menu,scores,index):
    """Summarize the actual payload, including roles currently left empty."""
    view=observer.view
    act=menu.choices[index]
    if index==0 or index!=consider(menu,own,scores)[1]:
        raise ValueError('no eligible read')
    d,=[a for a in view.project(history).decisions
        if a.projection.contract.name==(act.service,act.method)]
    contract=d.projection.contract
    chosen,trace=observer.assignments(history,own,d)
    if chosen!=dict(act.arguments):
        raise ValueError('candidate does not match the public assignment')
    grid=d.projection.grid
    machine=view.policy.base.policy.dialogue.interpreter
    binding=machine.binding_scores(grid)
    alternatives={f.role:f for f in proposals(view.policy,observer.table,history,own,d,observer.learned)}
    tokens=[speech(*t) for t in history]
    vocab=[set(seq) for seq in tokens]
    features=[]
    keys=contract.required+contract.optional
    for k in keys:
        v=chosen.get(k)
        seq=surface(v) if v else ()
        asks=field_observations(history,own,act.service,k)
        last=max(asks,default=-1)
        cells=grid[k]
        matches=[i for i,x in enumerate(cells) if x.value==v]
        cell=cells[matches[0]] if matches else None
        p=probabilities(binding[k])
        support=p[matches[0]] if matches else 0.
        linked=cell.typed if cell else ()
        quoted=cell.quotes if cell else ()
        positions=[x.step//2 for x in linked if x.step>=0]+[x[1]//2 for x in quoted if x[1]>=0]
        spec=view.policy.base.policy.dialogue.sources.fields[act.service][k]
        related=words(k)|words(spec['description'])
        categories=spec['possible_values']
        hits=[j for j,obs in enumerate(tokens) if seq and
              any(tuple(obs[i:i+len(seq)])==seq for i in range(len(obs)-len(seq)+1))]
        alts=alternatives.get(k)
        witnesses=trace[k][1] if k in trace else ()
        gap=prob=count=0.
        if alts:
            evidence=observer.model(torch.from_numpy(alts.features)).numpy()
            j=alts.values.index(v)
            count=len(evidence)
            gap=evidence[j]-np.delete(evidence,j).max()
            prob=probabilities(evidence)[j]
            witnesses=alts.sources[j]
        row=(k in contract.required, v is not None,k in d.extra,k in trace,d.values.get(k) is not None,
             len(asks),len(own)-last,last==len(own),asks.get(last,0),
             len(cells),bool(cell),support,p[0],p.max(),float(-p@np.log(p.clip(1.e-30))),
             len(linked),len(quoted),len(positions),last in positions,len(own) in positions,
             len(categories),spec['is_categorical'],len(seq),len(hits),last in hits,0 in hits,
             len(own) in hits,sum(v==x for x in chosen.values()),
             max(len(related&z) for z in vocab),len(related&vocab[-1]),
             max((len(related&vocab[j]) for j in hits),default=0),
             len(witnesses),count,gap,prob,
             *(sum(w.channel==ch for w in witnesses) for ch in Channel),
             max((w.support for w in witnesses),default=0),
             max((w.support/w.total for w in witnesses if w.total),default=0),
             *observer.table.describe(k,v))
        features.append(row)
    scores=np.asarray(scores,dtype=np.float32)
    others=np.delete(scores,index)
    context=np.asarray((*menu.features[index],len(scores),scores[index],scores[0],scores[index]-scores[0],
                        scores[index]-others.max(),probabilities(scores)[index]),dtype=np.float32)
    if not features:
        raise ValueError('at least one role required for evidence')
    return Evidence(context,np.array(features,dtype=np.float32),keys)


class Readiness(torch.nn.Module):
    """Role order is arbitrary. Score the whole proposal and its residual errors."""
    def __init__(self,context,role):
        super().__init__()
        nn=torch.nn
        self.register_buffer('center',torch.zeros(context+role))
        self.register_buffer('scale',torch.ones(context+role))
        self.context=nn.Sequential(nn.Linear(context,64),nn.SiLU(),nn.Linear(64,32),nn.SiLU())
        self.role=nn.Sequential(nn.Linear(role,32),nn.SiLU(),nn.Linear(32,32),nn.SiLU())
        self.correct=nn.Linear(32,1)
        self.whole=nn.Sequential(nn.Linear(96,32),nn.SiLU(),nn.Linear(32,1))

    def prepare(self,context,roles):
        a,b=context.asinh(),roles.asinh()
        self.center.copy_(torch.cat([x.mean(0) for x in (a,b)]))
        self.scale.copy_(torch.cat([x.std(0,correction=0).clamp_min(.001) for x in (a,b)]))

    def forward(self,context,roles,valid,*,blind=False):
        w=context.shape[1]
        h=self.context((context.asinh()-self.center[:w])/self.scale[:w])
        z=self.role((roles.asinh()-self.center[w:])/self.scale[w:])
        mean=(z*valid[...,None]).sum(1)/valid.sum(1,keepdim=True).clamp_min(1)
        peak=z.masked_fill(~valid[...,None],-torch.inf).amax(1)
        evidence=torch.cat((mean,peak),-1)
        if blind:
            evidence=torch.zeros_like(evidence)
        return self.whole(torch.cat((h,evidence),-1)).squeeze(-1),self.correct(z).squeeze(-1)

    @torch.inference_mode()
    def score(self,x,*,blind=False):
        z,_=self(torch.from_numpy(x.context[None]),torch.from_numpy(x.roles[None]),
                 torch.ones(1,len(x.roles),dtype=torch.bool),blind=blind)
        if not torch.isfinite(z).all():
            raise ValueError('invalid readiness score')
        return float(z.item())

    def save(self,path):
        np.savez_compressed(path,**{k:v.detach().cpu().numpy() for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as data:
            model=cls(data['context.0.weight'].shape[1],data['role.0.weight'].shape[1])
            model.load_state_dict({k:torch.from_numpy(data[k]) for k in data.files})
        return model.eval()
