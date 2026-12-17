"""Public, incremental circuit representation for both wire policies.

Only a static schema action or a live wire can be chosen. The indices used inside a
batch are local addresses in working memory, never predictions of text offsets.
"""
from functools import lru_cache
import json
from .. import schema
from ..sop import parse
from ..vm import Refused
from . import runtime
from .editor import PUBLIC, TYPES, ALLOWED, OBJECT_TYPES
from .editor_scene import BOOK, V2, ROOT

# The rendering palette may grow independently of the feature dictionary of a fitted model.
SHAPE_FEATURES = frozenset(BOOK['shape'] if V2 else
                           json.loads((ROOT/'models/editor/features-v1.json').read_text())['shapes'])

HOST = frozenset(k for k in ALLOWED if k=='tool.draw-render' or k=='tool.draw-check' or k=='tool.halt')
OPS = [None,*sorted(ALLOWED-HOST)]
SLOTS = [[key for key,_ in schema.PARAMS[op]] if op else [] for op in OPS]
CLASSES = [None,*sorted({TYPES[op,key] for op,keys in zip(OPS,SLOTS) for key in keys}|set(OBJECT_TYPES))]
S = len(PUBLIC)
BINS = 16384
D = 1024


@lru_cache(512)
def graph(sop, ordered=True):
    rows=runtime.request('graph',syntax=[vars(w) for w in parse(sop)],ordered=ordered)
    return tuple(sorted((v,k,tuple(sorted(set(map(tuple,links))))) for v,k,links in rows))


def occurrences(inputs):
    syntax=[vars(w) for w in inputs if w.type.startswith('syntax.')]
    return {word:set(roles) for word,roles in runtime.request('occurrences',syntax=syntax)}


def type_id(w):
    return CLASSES.index(w.type) if w.type in CLASSES else 0


@lru_cache(1)
def _constants():
    rows=runtime.request('constants')
    return {w.id:tuple(map(tuple,fs)) for w,fs in zip(PUBLIC,rows,strict=True)}


def const_features(w):
    return _constants()[w.id]


def mask():
    result = []
    for op,keys in zip(OPS,SLOTS):
        rows=[]
        for key in keys:
            target = TYPES[op,key]
            rows.append([actual==target or target=='draw.object' and actual in OBJECT_TYPES
                         for actual in CLASSES])
        while len(rows)<3:
            rows.append([False]*len(CLASSES))
        result.append(rows)
    return result


class Representation:
    """Batch adapter for the exact browser encoder. Only the teacher knows future actions."""
    def __init__(self,state,inputs,groups=()):
        self.state=list(state)
        self.inputs=list(inputs)
        self.groups=list(groups)
        self.memory={w.id:w for w in (*PUBLIC,*self.state,*self.inputs)}
        self.history=[]
        for group in self.groups:
            self._record(group)
        self._refresh()

    def _record(self,events):
        self.memory.update((w.id,w) for w in events)
        self.history.extend(w.type for w in events if w.type.startswith('tool.'))

    def _encode(self,query=None):
        try:
            return runtime.request('representation',state=list(map(vars,self.state)),
                                   inputs=list(map(vars,self.inputs)),query=query,
                                   groups=[list(map(vars,g)) for g in self.groups])
        except Refused as exc:
            raise ValueError(str(exc)) from exc

    def _refresh(self):
        data=self._encode()
        self.features=[tuple(map(tuple,f)) for f in data['features']]
        self.handles=data['handles']
        self.types=data['types']
        self.steps=data['steps']
        self.address={w.id:i for i,w in enumerate(PUBLIC)}
        self.address.update((k,i) for i,k in enumerate(self.handles,S) if k is not None)

    def abstract(self,v):
        return self._encode(v)['classified']

    def add(self,events):
        self.groups.append(list(events))
        self._record(self.groups[-1])
        self._refresh()

    def target(self,w,step):
        if not w:
            return step,0,-1,-1,-1
        action=OPS.index(w.type)
        params=[self.address[w.get(key)] for key in SLOTS[action]]
        if any(p>=S+step for p in params):
            raise ValueError('Argument unavailable at decision time')
        return (step,action,*params,*([-1]*(3-len(params))))


def demonstration(state,inputs,trace):
    # Send a whole turn in one IPC call. The encoder receives one executed
    # group at a time and the test suite checks every prefix independently.
    groups=[]
    for w in trace:
        if w.type.startswith('tool.'):
            if w.type in HOST:
                break
            groups.append([])
        if not groups:
            raise ValueError('Observation without a producer')
        groups[-1].append(w)
    rep=Representation(state,inputs,groups)
    answers=[rep.target(g[0],step) for g,step in zip(groups,rep.steps[:-1],strict=True)]
    answers.append(rep.target(None,rep.steps[-1]))
    return rep,answers
