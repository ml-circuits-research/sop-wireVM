"""Ground operation arguments relative to the last observed call and subsequent evidence."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import torch

from .answer_interpretation import Channel
from .argument_sources import Decision
from .discourse import words, surface
from .projected_turn import Projection
from .result_focus import speech


@dataclass(frozen=True)
class Observation:
    value: str
    step: int
    channel: str
    start: int = -1
    end: int = -1
    support: int = 0
    total: int = 0


@dataclass(frozen=True)
class Axis:
    key: str
    values: tuple
    sources: tuple


@dataclass(frozen=True)
class ChangeSpace:
    original: Decision
    axes: tuple
    features: np.ndarray
    boundary: int

    @property
    def sizes(self):
        return tuple(len(a.values) for a in self.axes)

    def targets(self, arguments):
        return [a.values.index(arguments.get(a.key)) if arguments.get(a.key) in a.values else 0
                for a in self.axes]

    def select(self, indices):
        p = self.original.projection
        selected, extra = {}, {}
        for a,i in zip(self.axes,indices,strict=True):
            if not 0<=i<len(a.values):
                raise ValueError('invalid assignment')
            value = a.values[i]
            if value is None:
                continue
            key = a.key
            previous = self.original.extra.get(key)
            if previous and previous.value==value:
                extra[key] = previous
                continue
            cell = next((c for c in p.grid[key] if c.value==value),None)
            if cell and (cell.typed or cell.quotes):
                selected[key] = cell
            elif a.sources[i]:
                extra[key] = a.sources[i][-1]
            else:
                raise ValueError('missing value witness')
        complete = set(p.contract.required)<=selected.keys()
        return Decision(Projection(p.movement,p.contract,p.grid,selected,complete),extra)


@lru_cache(maxsize=65536)
def mentions(table, text, sop, origin, categorical, options):
    spec = dict(is_categorical=categorical,possible_values=options)
    return table.resolve((text,sop),spec,origin)


@lru_cache(maxsize=65536)
def describe(table, role, value):
    return table.describe(role,value)


class ObservationFrame:
    """A frame can be shared across competing contracts on the same prefix."""
    def __init__(self, policy, prefix, table):
        if not prefix or len(prefix)%2!=1 or any(p[2] for p in prefix[::2]):
            raise ValueError('the last observation must be a user message')
        self.table = table
        self.sources = policy.base.policy.dialogue.sources
        self.origin = policy.base.evidence.origin
        self.now = len(prefix)-1
        self.last = next((j for j in range(self.now-1,0,-2) if prefix[j][2]),-1)
        self.call = prefix[self.last][2] if self.last>=0 else None
        self.new = [(j,*prefix[j][:2]) for j in range(self.last+1,len(prefix),2)]
        self.tokens = {j:speech(text,sop) for j,text,sop in self.new}
        self.vocab = {j:set(values) for j,values in self.tokens.items()}
        self.together = set().union(*self.vocab.values())

    def evidence(self, contract, key, spec):
        values = defaultdict(list)
        same = self.call is not None and self.call[0][0]==contract.service
        if same:
            _,args,rows = self.call
            if key in args:
                v = args[key]
                values[v].append(Observation(v,self.last,'@call'))
            column = Counter(r.get(key) for r in rows)
            for v in sorted(x for x in column if x):
                phrase = surface(v)
                cited = [Observation(v,j,'@user',i,i+len(phrase)) for j,tokens in self.tokens.items()
                         for i,w in enumerate(tokens) if phrase and w==phrase[0]
                         and tokens[i:i+len(phrase)]==phrase]
                if column[v]==len(rows) or cited:
                    values[v].append(Observation(v,self.last,'@result',support=column[v],total=len(rows)))
                    values[v].extend(cited)
        opts = tuple(spec['possible_values'])
        for j,text,sop in self.new:
            for v,found in mentions(self.table,text,sop,self.origin,spec['is_categorical'],opts).items():
                for e in found:
                    if e.channel!=Channel.STANCE.value:
                        values[v].append(Observation(v,j,e.channel,e.start,e.stop,e.support,e.total))
        return values

    def project(self, decision):
        p = decision.projection
        c = p.contract
        fields = self.sources.fields[c.service]
        defaults = self.sources.defaults[c.name]
        same = self.call is not None and self.call[0][0]==c.service
        chosen = decision.values
        features,changes,axes = [],[],[]
        for key,cells in p.grid.items():
            spec = fields[key]
            seen = self.evidence(c,key,spec)
            original = {a.value:a for a in cells}
            if None not in original:
                raise ValueError('expected unassigned alternative')
            values = tuple(dict.fromkeys((None,*original,chosen.get(key),*sorted(seen))))
            axes.append(Axis(key,values,tuple(tuple(seen.get(v,())) for v in values)))
            role = words(key)
            about = words(spec['description'])
            last = self.call[1].get(key) if same else None
            results = self.call[2] if same else ()
            observed = {row[key] for row in results if key in row}
            common = (key in c.required,c.transactional,p.movement is not None,
                      spec['is_categorical'],len(spec['possible_values']),len(values),len(cells),
                      key in defaults,key in chosen,len(self.together & role),len(self.together & about))
            for v,records in zip(values,axes[-1].sources,strict=True):
                cell = original.get(v)
                old = cell.features if cell else (0.,)*len(cells[0].features)
                users = [e for e in records if e.step>self.last]
                addrs = set(e.step for e in users)
                if cell:
                    addrs.update(e.step for e in cell.typed if e.step%2==0)
                    addrs.update(step for _,step,_,_ in cell.quotes if step%2==0)
                newest = max(addrs,default=-1)
                bag = set(surface(v)) if v else set()
                channels = {e.channel for e in records}
                local = set()
                for e in users:
                    tokens = self.tokens[e.step]
                    local.update(tokens[max(0,e.start-2):e.start])
                    local.update(tokens[e.end:e.end+2])
                features.append((*old,*common,v is None,cell is not None,v==chosen.get(key),
                     key in decision.extra and decision.extra[key].value==v,
                     v is not None and v==defaults.get(key),v in spec['possible_values'],
                     v is not None and any(w==v and k!=key for k,w in chosen.items()),
                     len(bag),len(bag&self.together),len(role&local),len(about&local),
                     len(records),len(addrs),max((e.support for e in users),default=0),
                     max((e.support/e.total for e in users if e.total),default=0),
                     *(ch.value in channels for ch in Channel if ch!=Channel.STANCE),
                     *describe(self.table,key,v)))
                changes.append((self.last>=0,same,same and self.call[0]==c.name,self.now-self.last,
                     last is not None,len(results),len(observed),v is not None and v==last,
                     v in observed,v in observed and v!=last,'@result' in channels,
                     '@call' in channels,any(j<self.last for j in addrs),newest>self.last,
                     newest==self.now,self.now-newest,len(users),sum(e.step==self.now for e in users),
                     len(role & self.vocab[self.now]),len(about & self.vocab[self.now]),
                     len(bag & self.vocab[self.now]),last is not None and v!=last and newest>self.last,
                     v in observed and newest>self.last))
        if not features:
            return ChangeSpace(decision,(),np.empty((0,0),np.float32),0)
        x = np.concatenate((np.asarray(features,np.float32),np.asarray(changes,np.float32)),axis=1)
        return ChangeSpace(decision,tuple(axes),x,len(features[0]))


def padded(count):
    count = np.asarray(count,np.int64)
    ix = np.arange(max(1,int(count.max(initial=0))))[None,:]
    return np.where(ix<count[:,None],np.cumsum(count)[:,None]-count[:,None]+ix+1,0)


def unique_choices(scores):
    best,indices = scores.max(-1)
    return indices.masked_fill((scores==best[...,None]).sum(-1)!=1,0)


def assignment_batch(spaces,boundary):
    data = [s.features for s in spaces if s.axes]
    if not data:
        return None,None
    if any(s.boundary!=boundary for s in spaces if s.axes):
        raise ValueError('unexpected feature boundary')
    sizes = [n for s in spaces for n in s.sizes]
    offsets = np.pad(padded(sizes),((1,0),(0,0)))
    index = offsets[padded([len(s.axes) for s in spaces])]
    x = np.pad(np.concatenate(data),((1,0),(0,0)))
    batch = torch.from_numpy(x[index])
    mask = torch.from_numpy(index!=0)
    return batch,mask


@torch.inference_mode()
def assignments(spaces, models, boundary):
    """Each (model, relative) independently assigns the same observed alternatives."""
    batch,mask = assignment_batch(spaces,boundary)
    if batch is None:
        return [[s.original for s in spaces] for _ in models]
    shared = batch.clone()
    shared[...,boundary:] = 0
    output = []
    for model,relative in models:
        scores = model(batch if relative else shared,mask)
        if not torch.isfinite(scores).all():
            raise ValueError('non-finite assignment score')
        choices = unique_choices(scores).tolist()
        output.append([s.select(i[:len(s.axes)]) for s,i in zip(spaces,choices,strict=True)])
    return output
