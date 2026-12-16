"""A text value is a contiguous address in one observed, reader-accepted message."""
from dataclasses import dataclass
import numpy as np

from . import dialogue_space as space, discourse as m


@dataclass(frozen=True)
class Passage:
    step: int
    text: str
    offsets: tuple
    start: int

    def matches(self, value):
        if not value:
            return
        ends = {end:j for j,(_,end) in enumerate(self.offsets)}
        for i,(start,_) in enumerate(self.offsets):
            j = ends.get(start+len(value))
            if j is not None and self.text.startswith(value,start):
                yield self.start+i,self.start+j


class Memory:
    def __init__(self):
        self.parts = []
        self.tokens = []
        self.length = 0

    def add(self, step, text, sop, speaker):
        if not sop:
            return
        tokens, offsets = space.encode([(0,text,sop)],{})
        if not offsets:
            return
        # Keep each passage's edges inside that passage. Column 1 and the final column
        # carry the turn and the speaker bit.
        tokens[:,4::2] += self.length
        tokens[:,1] = step+1
        self.parts.append(Passage(step,text,tuple(offsets),self.length))
        self.tokens.append(np.column_stack((tokens, np.full(len(tokens),speaker,np.int32))))
        self.length += len(tokens)

    def matrix(self):
        if not self.tokens:
            return np.empty((0,space.WIDTH+1), np.int32)
        return np.concatenate(self.tokens,axis=0)

    def matches(self,value):
        return [pair for part in self.parts for pair in part.matches(value)]

    def witness(self, first, last, now):
        for p in self.parts:
            if p.step <= now and p.start <= first <= last < p.start+len(p.offsets):
                value,(lo,hi) = space.quote(p.text,p.offsets,first-p.start,last-p.start)
                return p.step,lo,hi,value
        raise ValueError('The span must be contained in one observed message.')


def coordinates(schema):
    slots = {(s['service_name'],f['name']):f for s in schema for f in s['slots']}
    questions, methods = [], {}
    for c in m.contracts(schema):
        menu = {}
        for k in c.required + c.optional:
            field = slots[c.service,k]
            if field['is_categorical']:
                continue
            key = m.surface(k.replace('_',' '))
            description = m.surface(field['description'])
            menu[k] = len(questions)
            questions.append([space.symbol(w) for w in key + description])
        methods[c.name] = menu
    if not questions:
        return methods, np.empty((0,0),np.int32)
    width = max(len(q) for q in questions)
    matrix = np.array([q+[0]*(width-len(q)) for q in questions],np.int32)
    return methods,matrix
