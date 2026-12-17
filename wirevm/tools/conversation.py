"""Read-only Python records for metrics. Node supplies the resolved graph and all transitions."""
from dataclasses import dataclass, asdict
from functools import cached_property
from .runtime import request


@dataclass(frozen=True)
class Fact:
    subject: str
    category: str
    field: str
    value: str
    turn: int
    speaker: str
    positive: bool


@dataclass(frozen=True)
class World:
    journal: tuple = ()
    topic: str = ''
    waiting: tuple = ()
    clarification: tuple = ()
    mentions: tuple = ()
    entities: tuple = ()

    @classmethod
    def projected(cls, data):
        w=data['world']
        world=cls(tuple(Fact(**r) for r in w['journal']),w['topic'],tuple(w['waiting']),
                  (w['clarification'][0],tuple(w['clarification'][1])) if w.get('clarification') else (),
                  tuple(map(tuple,w['mentions'])),tuple(map(tuple,w['entities'])))
        world.__dict__['_snapshot']=dict(facts=data['facts'],links=data['links'])
        return world

    @cached_property
    def _snapshot(self):
        # Standalone evaluation fixtures have a journal but no open session.
        return request('facts',world=asdict(self))

    @cached_property
    def paths(self):
        # Source scenarios describe relations, never runtime entity identifiers.
        paths={}
        for key,parent,role in self.entities:
            paths[key]=paths.get(parent,parent)+'/'+role
        return paths

    def path(self,key):
        return self.paths.get(key,key)

    def current(self):
        return {(f['subject'],f['field']):Fact(**f) for f in self._snapshot['facts']}

    def links(self):
        return {k:(category,turn) for k,category,turn in self._snapshot['links']}

    def view(self):
        return (tuple(sorted((k,f.value,f.positive,f.category) for k,f in self.current().items())),
                self.topic,self.waiting,self.clarification,self.entities)
