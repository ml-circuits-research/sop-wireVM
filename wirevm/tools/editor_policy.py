"""Public, incremental circuit representation for both wire policies.

Only a static schema action or a live wire can be chosen. The indices used inside a
batch are local addresses in working memory, never predictions of text offsets.
"""
from collections import Counter, defaultdict
from functools import lru_cache
import json, os, re
from .. import schema
from ..sop import REF, STR, parse
from .editor import PUBLIC, TYPES, ALLOWED, OBJECT_TYPES
from .editor_scene import INK, BOOK, V2, ROOT

# The rendering palette may grow independently of the feature dictionary of a fitted model.
SHAPE_FEATURES = frozenset(BOOK['shape'] if V2 else
                           json.loads((ROOT/'models/editor/features-v1.json').read_text())['shapes'])

HOST = frozenset(k for k in ALLOWED if k=='tool.draw-render' or k=='tool.draw-check' or k=='tool.halt')
OPS = [None,*sorted(ALLOWED-HOST)]
SLOTS = [[key for key,_ in schema.PARAMS[op]] if op else [] for op in OPS]
CLASSES = [None,*sorted({TYPES[op,key] for op,keys in zip(OPS,SLOTS) for key in keys}|set(OBJECT_TYPES))]
MEMORY = frozenset(t for row in parse((ROOT/'worlds/editor/state.sop').read_text())
                   if row.get('name')=='memory' for t in row.all('type'))
S = len(PUBLIC)
BINS = 16384
D = 1024


def syntax_slots(w):
    """A repeated key is ordered inside its source wire, independently of wire IDs."""
    count = Counter(name for name,_,_ in w.slots)
    seen = Counter()
    for name,t,value in w.slots:
        seen[name] += 1
        role = name if count[name] == 1 else f'{name}[{seen[name]}]'
        yield role,t,value


@lru_cache(32768)
def graph(sop,ordered=True):
    """For each literal retain its own role, governing verb and referential path.
    The order of wires, surface offsets, capitalization and neighboring tokens are irrelevant.
    """
    wires=parse(sop or '')
    objects={w.id:w for w in wires}
    outgoing=defaultdict(list)
    direct=defaultdict(set)
    for w in wires:
        for key,t,ref in (syntax_slots(w) if ordered else w.slots):
            if t==REF:
                outgoing[w.id].append((key,ref))
        # Relations are themselves wires with references to their two endpoints.
        for a in w.all('from'):
            for b in w.all('to'):
                if a in objects and b in objects:
                    outgoing[a].append((w.type+'/'+str(w.get('marker','')).casefold(),b))
    for root in wires:
        for v in root.all('verb'):
            todo=[(root.id,'',frozenset())]
            while todo:
                key,path,visited=todo.pop()
                if key in visited:
                    continue
                direct[key].add((v.casefold(),path))
                for role,dest in outgoing[key]:
                    todo.append((dest,path+'/'+role,visited|{key}))
    result=[]
    for w in wires:
        for k,t,value in (syntax_slots(w) if ordered else w.slots):
            if t!=STR:
                continue
            result.append((value.casefold(),w.type+'/'+k,tuple(sorted(direct[w.id]))))
    return tuple(sorted(result))


def occurrences(inputs):
    """Match the ordered children of a repeated slot to their cited strings.

    No sorting by object ID, node position or sentence offset. An ambiguous
    label may contribute multiple roles. Non-repeated slots contribute none.
    """
    syntax={w.id:w for w in inputs if w.type.startswith('syntax.')}
    result=defaultdict(set)
    for w in syntax.values():
        counts=Counter(k for k,_,_ in w.slots)
        for (name,kind,v),(role,_,_) in zip(w.slots,syntax_slots(w)):
            if counts[name]<2:
                continue
            key=f'{w.type}/{role}/{counts[name]}'
            if kind==STR:
                result[v.lower()].add(key)
            elif kind==REF and v in syntax:
                for _,value in syntax[v].strings():
                    result[value.lower()].add(key)
    return result


@lru_cache(200000)
def bucket(text):
    # The same UTF-8 feature hashing in Python and the JS runtime.
    n = 2166136261
    for b in text.encode():
        n = ((n ^ b)*16777619) & 0xffffffff
    return 1+n%(BINS-1)


@lru_cache(32768)
def pair(role,value):
    return bucket(role),bucket(value),bucket(role+'='+value)


def type_id(w):
    return CLASSES.index(w.type) if w.type in CLASSES else 0


def const_features(w):
    return (pair('type',w.type),pair('constant',w.id))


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
    """Wire roles, links, observed slots, and evidence for a handle. No raw text."""
    def __init__(self,state,inputs,ordered=V2 or os.environ.get("WIREVM_EDITOR_ORDER")=="joint"):
        if any(not w.type.startswith('draw.') and w.type not in MEMORY for w in state):
            raise ValueError('model state must contain only board and world observations')
        self.ordered = ordered
        self.occurrences = occurrences(inputs)
        self.candidates = {}
        self.memory = {w.id:w for w in PUBLIC}
        self.memory.update((w.id,w) for w in (*state,*inputs))
        self.address = {w.id:i for i,w in enumerate(PUBLIC)}
        self.features = []
        self.handles = []
        self.types = []
        self.paths = defaultdict(set)
        self.evidence = defaultdict(set)
        self.properties = defaultdict(list)
        self.highlight = defaultdict(set)
        self.labels = set()
        self.history = []
        for w in state:
            if w.type in OBJECT_TYPES:
                self.labels.add(w.get('label').lower())
            if w.type=='draw.view':
                self.properties[w.get('object')].append(w)
            if w.type=='draw.pending' or w.type=='draw.focus':
                for k,v in w.refs():
                    self.highlight[v].add(w.type+'/'+k)
        for w in inputs:
            for k,v in w.refs():
                self.paths[v].add(w.type+'/'+k)
        syntax = ' '.join(str(w) for w in inputs if w.type.startswith('syntax.'))
        for value,role,links in graph(syntax,ordered):
            self.evidence[value].add(pair('mention',role))
            for verb,path in links:
                self.evidence[value].add(pair('path',path))
                self.evidence[value].add(pair('verb-path',verb+path))
        for w in state:
            self.append(w,'state')
        for w in inputs:
            self.append(w,'input')
        self.decision()

    def abstract(self,v):
        if v in self.labels:
            return '$object'
        if v in INK:
            return '$colour'
        if v in SHAPE_FEATURES:
            return '$shape'
        if re.fullmatch(r'[+-]?\d+', v):
            return '$number'
        return v

    def describe(self,w,source):
        yield pair('type',w.type)
        yield pair('source',source)
        for k in sorted(self.paths[w.id]):
            yield pair('incoming',k)
        for k in sorted(self.highlight[w.id]):
            yield pair('marked',k)
        slots = syntax_slots(w) if self.ordered and w.type.startswith('syntax.') else w.slots
        for name,t,value in slots:
            role = w.type+'/'+name
            if t==REF:
                target = self.memory[value]
                yield pair(role,target.type)
                if target.type=='vm.value':
                    yield pair(role,target.get('text').lower())
                if target.type in OBJECT_TYPES:
                    for item in sorted(self.evidence[target.get('label').lower()]):
                        yield pair(role+'/binding',str(item[2]))
                if value in self.address and self.address[value]<S:
                    yield pair(role,value)
                if value in self.address and self.address[value]>=S:
                    yield pair(role+'/distance',str(len(self.features)+S-self.address[value]))
            else:
                value = value.lower()
                yield pair(role,value)
                if w.type.startswith('syntax.'):
                    yield pair('word',value)
                    yield pair('abstract/'+name,self.abstract(value))
                if w.type=='vm.value' or w.type in OBJECT_TYPES and name=='label':
                    yield pair('class',self.abstract(value))
                    yield from sorted(self.evidence[value])
        for view in self.properties[w.id]:
            if V2:
                for role,ref in view.refs():
                    other=self.memory[ref]
                    if ref==w.id or other.type not in OBJECT_TYPES:
                        continue
                    for key in sorted(self.evidence[other.get('label').lower()]):
                        yield pair('linked/'+role,str(key[2]))
            for k,val in view.strings():
                if k!='label' and val:
                    yield pair('property/'+k,val)
                    if val.lower() in self.evidence:
                        yield pair('matched',k)
                        yield from sorted(self.evidence[val.lower()])

    def append(self,w,source):
        if w.id in self.address:
            raise ValueError('duplicate id '+w.id)
        self.address[w.id]=S+len(self.features)
        if w.type in OBJECT_TYPES:
            keys=self.occurrences.get(w.get('label').lower())
            if keys:
                self.candidates[self.address[w.id]]=sorted(keys)
        self.handles.append(w.id)
        self.types.append(type_id(w))
        self.features.append(tuple(self.describe(w,source)))

    def decision(self):
        self.features.append((pair('control','choose'),pair('calls',str(len(self.history))),
                              pair('last',self.history[-1] if self.history else 'start')))
        self.types.append(0)
        self.handles.append(None)

    def add(self,events):
        self.memory.update((w.id,w) for w in events)
        for w in events:
            if w.type.startswith('tool.'):
                self.history.append(w.type)
            self.append(w,'execution')
        self.decision()

    def target(self,w):
        if not w:
            return len(self.features)-1,0,-1,-1,-1
        action=OPS.index(w.type)
        params=[self.address[w.get(key)] for key in SLOTS[action]]
        assert all(0<=p<S+len(self.features)-1 for p in params)
        return (len(self.features)-1,action,*params,*([-1]*(3-len(params))))


def demonstration(state,inputs,trace):
    rep=Representation(state,inputs)
    answers=[]
    group=[]
    for w in trace:
        if w.type.startswith('tool.'):
            if group:
                rep.add(group)
                group=[]
            if w.type in HOST:
                break
            answers.append(rep.target(w))
        group.append(w)
    answers.append(rep.target(None))
    return rep,answers
