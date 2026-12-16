"""Score the result of a proposed read or clarification using visible evidence only."""
from dataclasses import dataclass

import numpy as np
import torch
from torch import nn

from .conditional_action import alternatives
from .intervention import Act
from .question_sources import menus, addresses, assigned


@dataclass(frozen=True)
class Choice:
    method: tuple
    field: str
    args: tuple

    def action(self):
        if self.field:
            return None, Act.ask(self.method[0], [self.field])
        return (self.method,dict(self.args)),None


def on_axis(space, axis, value, start, initial, revised):
    # Features shared among contracts. Never encode a service, key or value by its ID.
    index = axis.values.index(value)
    key = axis.key
    return np.concatenate((space.features[start+index],
                           [value is not None, initial.get(key)==value, revised.get(key)==value,
                            initial.get(key)==revised.get(key),len(axis.values)]))


@torch.inference_mode()
def actions(actor, linked, messages, questions):
    if not messages or len(messages)!=len(questions)+1:
        raise ValueError('each reply must follow its own question')
    history = []
    for text,sop in messages:
        if history:
            history.append(('',None,None))
        history.append((text,sop,None))
    opts,spaces = menus(actor,history)
    enriched = [addresses(s,questions) for s in spaces]
    if questions:
        pairs, support = assigned(enriched,linked,actor.boundary)
    else:
        pairs, support = alternatives(spaces,actor.revision,actor.boundary)

    choices, rows = [], []
    for j,(pair,s) in enumerate(zip(pairs,enriched,strict=True)):
        c = pair.original.projection.contract
        if c.transactional or not c.required:
            continue
        left,right = pair.original.values,pair.revised.values
        a,b = {},{}
        offset = 0
        for axis in s.axes:
            k = axis.key
            a[k] = on_axis(s,axis,left.get(k),offset,left,right)
            b[k] = on_axis(s,axis,right.get(k),offset,left,right)
            offset += len(axis.values)
        seen = {k for q in questions if q.service==c.service for k in q.fields}
        common = (*opts.features[j],*support[j],j,len(questions),len(seen),
                  sum(k in left for k in c.required),sum(k in right for k in c.required),
                  sum(left.get(k)!=right.get(k) for k in c.required))
        for k in c.required:
            if k in seen:
                continue
            choices.append(Choice(c.name,k,()))
            rows.append((*common,1,0,0,0,0,*a[k],*b[k]))
        candidates = {}
        for args,features in ((left,a),(right,b)):
            if not set(c.required)<=args.keys():
                continue
            for subset in (args,{k:args[k] for k in c.required}):
                proposal = Choice(c.name,'',tuple(sorted(subset.items())))
                candidates.setdefault(proposal,features)
        for choice,features in candidates.items():
            args = dict(choice.args)
            pool = np.stack([features[k] for k in args])
            choices.append(choice)
            rows.append((*common,0,args==left,args==right,len(args)-len(c.required),
                         len(args)-len(set(args.values())),*pool.mean(0),*pool.max(0)))
    return choices,np.asarray(rows,dtype=np.float32)


class Effects(nn.Module):
    """Estimate the chance the choice supplies new information or yields the requested result."""
    def __init__(self,width):
        super().__init__()
        self.register_buffer('center',torch.zeros(width))
        self.register_buffer('scale',torch.ones(width))
        self.net = nn.Sequential(nn.Linear(width,96),nn.SiLU(),nn.Linear(96,48),
                                 nn.SiLU(),nn.Linear(48,1))

    @torch.no_grad()
    def prepare(self,x):
        features = x.asinh()
        self.center.copy_(features.mean(0))
        sd = features.std(0)
        self.scale.copy_(sd.masked_fill(sd<1e-4,1.))

    def forward(self,x):
        return self.net((x.asinh()-self.center)/self.scale).squeeze(-1)

    def save(self,path):
        np.savez_compressed(path,**{k:v.detach().cpu().numpy() for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as f:
            model = cls(len(f['center']))
            model.load_state_dict({k:torch.from_numpy(f[k]) for k in f.files})
        return model.eval()

    @torch.inference_mode()
    def decide(self,choices,x,threshold=.5):
        if not choices:
            return None,()
        score = self(torch.from_numpy(x)).sigmoid().numpy()
        if not np.isfinite(score).all():
            raise ValueError('invalid score')
        best = int(score.argmax())
        return (choices[best] if score[best]>threshold else None),tuple(map(float,score))


def with_contracts(catalog, messages, options, features, *, remap=None):
    """Expose direct public matches separately from the learned catalog ranking."""
    if not options:
        return features
    hits=np.stack([catalog.encode(sop)[1] for text,sop in messages])
    # A single word repeated across messages should not look like distinct evidence.
    focus=hits.max(0)
    links=np.concatenate((hits[0], hits[-1], focus, focus-focus.max(0)),axis=1)
    indices=[catalog.indices[choice.method] for choice in options]
    if remap is not None:
        indices=[remap[i] for i in indices]
    return np.concatenate((features,links[indices]),axis=1)
