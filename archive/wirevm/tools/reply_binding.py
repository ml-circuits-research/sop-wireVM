"""Interpret a reply in the coordinates of the action that elicited it."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from enum import IntEnum

import numpy as np
import torch

from ..sop import parse
from .argument_sources import cardinals, stance
from .dialogue_space import WORDS, aligned
from .discourse import surface, words
from .entry_evidence import dates
from .intervention import Kind
from .result_focus import speech
from .value_frames import spans


class Source(IntEnum):
    WIRE = 0
    COUNT = 1
    DATE = 2
    TIME = 3
    STANCE = 4
    TYPED = 5
    QUOTE = 6
    PRIOR = 7


@dataclass(frozen=True)
class Origin:
    turn: int
    kind: Source
    start: int
    end: int


@dataclass(frozen=True)
class Field:
    role: str
    values: tuple
    sources: tuple
    features: np.ndarray
    boundary: int

    def choose(self, scores):
        scores = np.asarray(scores)
        if scores.shape != (len(self.values),) or not np.isfinite(scores).all():
            raise ValueError('one finite score per candidate required')
        best = np.flatnonzero(scores == scores.max())
        index = best[0] if len(best) == 1 else 0
        if self.values[index] is not None and not self.sources[index]:
            raise ValueError('ungrounded field')
        return self.values[index]


@lru_cache(maxsize=12000)
def literals(text, sop, date):
    """Offsets refer to tokens within one user turn. Every span requires support."""
    if not sop:
        return ()
    tokens = surface(text)
    grounded = speech(text, sop)
    offsets = list(WORDS.finditer(text))
    candidates = []
    for pairs in aligned(tokens, parse(sop)).values():
        ids = sorted({i for i,_ in pairs})
        if not ids:
            continue
        lo, hi = ids[0], ids[-1]+1
        if hi-lo == len(ids) and all(grounded[lo:hi]):
            candidates.append((text[offsets[lo].start():offsets[hi-1].end()], Source.WIRE, lo, hi))
    for lo, hi, value in cardinals(tokens):
        if all(grounded[lo:hi]):
            candidates.append((value, Source.COUNT, lo, hi))
    if date is not None:
        for lo, hi, value in dates(tokens, date):
            if all(grounded[lo:hi]):
                candidates.append((value, Source.DATE, lo, hi))
        for (lo, hi), tag, value in spans(tokens, date.year):
            if tag == 'minute' and all(grounded[lo:hi]):
                candidates.append((value, Source.TIME, lo, hi))
    sign = stance(tokens)
    if sign is not None and stance(tuple(w for w in grounded if w)) == sign:
        candidates.append((str(sign), Source.STANCE, 0, len(tokens)))
    return tuple(candidates)


def field_observations(messages, actions, service, role):
    """A reply has exactly one inducing action, which may ask for several fields."""
    if len(actions)+1 != len(messages):
        raise ValueError('missing action between observations')
    return {t:len(a.fields) for t,a in enumerate(actions,1)
            if a.kind == Kind.REQUEST and a.service == service and role in a.fields}


def candidate_rows(policy, messages, actions, decision):
    c = decision.projection.contract
    sources = policy.base.policy.dialogue.sources
    now = len(actions)
    extras = defaultdict(list)
    vocabulary = [set(surface(t)) for t,_ in messages]
    for i,(text,sop) in enumerate(messages):
        for v,kind,lo,hi in literals(text,sop,policy.base.evidence.origin):
            extras[v].append(Origin(i,kind,lo,hi))
    old = decision.values
    for k,cells in decision.projection.grid.items():
        field = sources.fields[c.service][k]
        categories = set(field['possible_values'])
        asked = field_observations(messages,actions,c.service,k)
        last = max(asked,default=-1)
        name = words(k)
        desc = words(field['description'])
        origins = defaultdict(list)
        originals = {cell.value:cell for cell in cells}
        assert cells[0].value is None
        origins[None] = []
        for v,cell in originals.items():
            if v is None:
                continue
            for link in cell.typed:
                if link.step >= 0 and link.step%2 == 0:
                    origins[v].append(Origin(link.step//2, Source.TYPED, -1, -1))
            for _,step,start,end in cell.quotes:
                if step%2 == 0:
                    origins[v].append(Origin(step//2,Source.QUOTE,start,end))
        if k in decision.extra:
            addition = decision.extra[k]
            step = getattr(addition, 'evidence', addition).step
            if step>=0 and step%2 == 0:
                origins[addition.value].append(Origin(step//2,Source.PRIOR,-1,-1))
        for v,items in extras.items():
            if categories and v not in categories:
                continue
            for item in items:
                if item.kind == Source.STANCE and categories != {'True','False'}:
                    continue
                origins[v].append(item)
        rows = []
        for v,traces in origins.items():
            if any(t.turn<0 or t.turn>now for t in traces):
                raise ValueError('future origin')
            hits = {t.turn for t in traces}
            kinds = Counter(t.kind for t in traces)
            intersection = hits & asked.keys()
            latest = max(hits,default=-1)
            cell = originals.get(v)
            parent = cell.features if cell else (0.,)*len(cells[0].features)
            base = (*parent, v is None, cell is not None, v==old.get(k),
                    k in c.required, c.transactional, field['is_categorical'], len(categories),
                    len(v or ''), bool(v and v.isdecimal()), bool(v and v.istitle()),
                    len(surface(v or '')), len(hits), now-latest, 0 in hits, now in hits,
                    max((len(name & vocabulary[i]) for i in hits),default=0),
                    max((len(desc & vocabulary[i]) for i in hits),default=0),
                    *(kinds[tag] for tag in Source))
            addressed = (len(asked), now in asked, now-last, asked.get(now,0),
                         len(intersection), last in hits, latest in asked,
                         len(hits-intersection), max(intersection,default=-1),
                         sum(asked[i]==1 for i in intersection),
                         sum(i>last for i in hits if last>=0))
            rows.append((*base,*addressed))
        yield Field(k,tuple(origins),tuple(tuple(s) for s in origins.values()),
                    np.asarray(rows,dtype=np.float32),len(base))


class ReplyBinder(torch.nn.Module):
    """A shared score per grounded alternative, including explicit omission."""
    def __init__(self, width, boundary):
        super().__init__()
        self.boundary = boundary
        self.register_buffer('center',torch.zeros(width))
        self.register_buffer('scale',torch.ones(width))
        nn = torch.nn
        self.rank = nn.Sequential(nn.Linear(width,64),nn.SiLU(),nn.Linear(64,32),nn.SiLU(),nn.Linear(32,1))

    def prepare(self,x):
        z = x.asinh()
        self.center.copy_(z.mean(0))
        self.scale.copy_(z.std(0,correction=0).clamp_min(.001))

    def forward(self,x,blind=False):
        z = (x.asinh()-self.center)/self.scale
        if blind:
            z[...,self.boundary:] = 0
        return self.rank(z).squeeze(-1)

    @torch.inference_mode()
    def bind(self, fields, blind=False):
        x = torch.from_numpy(np.concatenate([a.features for a in fields]))
        scores = self(x,blind).split([len(a.values) for a in fields])
        return {a.role:v for a,s in zip(fields,scores,strict=True) if (v:=a.choose(s.numpy())) is not None}

    def save(self,path):
        np.savez_compressed(path,boundary=self.boundary,**{k:v.cpu().numpy() for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as data:
            model = cls(len(data['center']),int(data['boundary']))
            model.load_state_dict({k:torch.from_numpy(data[k]) for k in data.files if k!='boundary'})
        return model.eval()


def alternatives(view, messages, actions, models):
    """An observation before the first request is shared unchanged by all scorers."""
    opts = view.project(messages)
    prior = view.menu(messages,actions,opts)
    services = {a.service for a in actions if a.kind==Kind.REQUEST}
    changes = [{},{},{}]
    blind, addressed = models
    for d in opts.decisions:
        c = d.projection.contract
        if c.service not in services:
            continue
        fields = list(candidate_rows(view.policy,messages,actions,d))
        if fields:
            changes[0][c.name] = blind.bind(fields,blind=True)
            changes[1][c.name] = addressed.bind(fields)
            changes[2][c.name] = addressed.bind(fields,blind=True)
    return (prior,*(view.menu(messages,actions,opts,x) if x else prior for x in changes))
