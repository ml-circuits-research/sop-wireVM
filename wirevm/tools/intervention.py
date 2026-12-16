"""Structured questions and local proposals. Only the host can supply a further observation."""
from dataclasses import dataclass
from enum import IntEnum
from itertools import combinations

import numpy as np

from .acquisition import LocalView
from .destinations import terms
from .discourse import contracts
from .joint_transition import transitions


class Kind(IntEnum):
    STOP = 0
    REQUEST = 1
    CONFIRM = 2
    OPERATION = 3


@dataclass(frozen=True)
class Act:
    kind: Kind
    service: str = ''
    method: str = ''
    fields: tuple = ()
    arguments: tuple = ()
    transactional: bool = False

    @classmethod
    def ask(cls,service,fields):
        keys = tuple(sorted(fields))
        if not keys or len(keys)!=len(set(keys)):
            raise ValueError('expected a nonempty field set')
        return cls(Kind.REQUEST,service,fields=keys)

    @classmethod
    def propose(cls,c,values,draft=False):
        if not set(c.required)<=values.keys()<=set(c.required+c.optional):
            raise ValueError('invalid operation under this contract')
        if draft and not c.transactional:
            raise ValueError('cannot stage a read-only operation')
        kind = Kind.CONFIRM if draft else Kind.OPERATION
        return cls(kind,c.service,c.method,tuple(sorted(values)),tuple(sorted(values.items())),c.transactional)

    def follows(self,previous):
        """Check the identity of a pending draft, never authorization to execute it."""
        if self.kind!=Kind.OPERATION or not self.transactional:
            return True
        return previous==Act(Kind.CONFIRM,self.service,self.method,self.fields,self.arguments,True)


@dataclass(frozen=True)
class Menu:
    choices: tuple
    features: np.ndarray
    memory: int

    def masked(self):
        data = self.features.copy()
        data[:,self.memory:] = 0
        return Menu(self.choices,data,self.memory)


def unique_contract(catalog,service,values):
    options = [c for c in catalog if c.service==service and c.transactional and
               set(c.required)<=values.keys()<=set(c.required+c.optional)]
    return options[0] if len(options)==1 else None


class Interventions:
    """Build a choice from the public state before observing the next response."""
    def __init__(self,schema,policy,max_fields):
        self.catalog = contracts(schema)
        self.policy = policy
        self.fields = LocalView(schema,policy,None).fields
        self.max_fields = max_fields

    def observe(self,messages,actions):
        return self.menu(messages,actions,self.project(messages))

    def project(self,messages):
        """Nominations use only the available readings, independent of any binding changes."""
        prefix = []
        for text,sop in messages:
            if prefix:
                prefix.append(('',None,None))
            prefix.append((text,sop,None))
        return transitions(self.policy,prefix)

    def menu(self,messages,actions,opts,revisions=None):
        """Keep original estimates as features. Check eligibility on the actual bindings."""
        if len(messages)!=len(actions)+1 or any(a.kind not in (Kind.REQUEST,Kind.CONFIRM) for a in actions):
            raise ValueError('each follow-up must have a preceding intervention')
        words = [set(terms(sop)[0]) for _,sop in messages]
        now = 2*len(actions)
        current,earlier = words[-1],set().union(*words[:-1])
        last = actions[-1] if actions else None
        entries = {}
        for j,d in enumerate(opts.decisions):
            c = d.projection.contract
            keys = c.required+c.optional
            values = d.values if revisions is None else revisions.get(c.name,d.values)
            if not values.keys()<=set(keys):
                raise ValueError('binding outside the nominated contract')
            missing = set(c.required)-values.keys()
            role = {}
            for i,k in enumerate(keys):
                name,desc,categories,categorical = self.fields[c.service,k]
                cells = d.projection.grid[k]
                links = [a for cell in cells for a in cell.typed]
                quotes = [a for cell in cells for a in cell.quotes]
                role[k] = (i,k in c.required,k in values,k in d.extra,k in missing,
                           len(cells),len(links),len(quotes),sum(a.step==now for a in links),
                           sum(a[1]==now for a in quotes),categorical,len(categories),
                           len(name&current),len(name&earlier),len(desc&current),len(desc&earlier),
                           sum(bool(v) and v<=current for v in categories),
                           sum(bool(v) and v<=earlier for v in categories))
            past = [a for a in actions if a.service==c.service]
            previous = set(last.fields) if last and last.service==c.service else set()
            asked = {k for a in past if a.kind==Kind.REQUEST for k in a.fields}
            common = (*opts.features[j],j,len(keys),len(missing),len(current),len(earlier),
                      len(current-earlier),len(values))
            def add(action):
                # Requests common to two nominated methods denote one public action.
                if action in entries:
                    return
                selected = set(action.fields)
                pool = np.asarray([role[k] for k in action.fields],np.float32)
                if not len(pool):
                    pool = np.zeros((1,18),np.float32)
                base = (*common,action.kind==Kind.REQUEST,action.kind==Kind.CONFIRM,
                        action.kind==Kind.OPERATION,len(selected),len(missing-selected),
                        len(selected-missing),*pool.sum(0),*pool.max(0))
                memory = (len(past),bool(previous),len(previous),len(asked),len(asked&selected),
                          len(previous&selected),len(previous&values.keys()),len(previous&missing),
                          len(asked&missing),len(asked&values.keys()),action in past,action==last,
                          bool(last and last.kind==Kind.CONFIRM),bool(last and last.kind==Kind.REQUEST))
                entries[action] = (base,memory)
            if not missing:
                action = Act.propose(c,values)
                if action.follows(last):
                    add(action)
                if c.transactional and unique_contract(self.catalog,c.service,values)==c:
                    add(Act.propose(c,values,True))
            for n in range(1,min(self.max_fields,len(keys))+1):
                for group in combinations(keys,n):
                    add(Act.ask(c.service,group))
        if not entries:
            raise ValueError('no contracted action')
        head,tail = next(iter(entries.values()))
        x = np.zeros((len(entries)+1,len(head)+len(tail)),np.float32)
        for i,(features,memory) in enumerate(entries.values(),1):
            x[i] = (*features,*memory)
        return Menu((Act(Kind.STOP),*entries),x,len(head))
