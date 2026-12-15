"""Keep role alternatives, their source addresses and the original projected decision together."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .argument_sources import Decision
from .discourse import words
from .destinations import terms
from .projected_turn import Projection


@dataclass(frozen=True)
class Space:
    decision: Decision
    axes: tuple
    x: np.ndarray
    anchor: np.ndarray
    links: np.ndarray

    @property
    def sizes(self):
        return tuple(len(v) for _,v in self.axes)

    def targets(self,values):
        """Unknown targets are marginalized. Missing optional fields are supervised omissions."""
        c = self.decision.projection.contract
        if set(values)-set(c.required+c.optional):
            raise ValueError('unknown role')
        return tuple(options.index(values.get(k)) if values.get(k) in options and
                     (k in values or k in c.optional) else -1 for k,options in self.axes)

    def select(self,indices):
        d = self.decision
        p = d.projection
        selected,extra = {},{}
        for (k,vs),i in zip(self.axes,indices,strict=True):
            if not 0<=i<len(vs):
                raise ValueError('invalid role index')
            v = vs[i]
            if v is None:
                continue
            if k in d.extra and d.extra[k].value==v:
                extra[k] = d.extra[k]
            else:
                cell, = (a for a in p.grid[k] if a.value==v)
                if not (cell.typed or cell.quotes):
                    raise ValueError('unsupported value')
                selected[k] = cell
        full = set(p.contract.required)<=selected.keys()
        out = Decision(Projection(p.movement,p.contract,p.grid,selected,full),extra)
        if not out.complete:
            raise ValueError('incomplete assignment')
        return out


@lru_cache(maxsize=16384)
def literals(sop):
    return frozenset(terms(sop)[0]) if sop else frozenset()


def project(policy,prefix,d):
    """Encode options already available to the proposed method. No reply or target is read."""
    if not prefix or len(prefix)%2!=1 or any(obs for _,_,obs in prefix[::2]):
        raise ValueError('a user prefix cannot supply the next action')
    p = d.projection
    c = p.contract
    sources = policy.base.policy.dialogue.sources
    fields = sources.fields[c.service]
    defaults = sources.defaults[c.name]
    now = len(prefix)-1
    calls = [j for j,(_,_,obs) in enumerate(prefix) if obs]
    boundary = calls[-1] if calls else -1
    texts = [literals(sop) for _,sop,_ in prefix]
    axes,features,origins = [],[],[]
    for k,cells in p.grid.items():
        spec = fields[k]
        extra = d.extra.get(k)
        alternatives = {a.value:a for a in cells if k in c.optional or a.value is not None}
        if extra:
            alternatives.setdefault(extra.value,None)
        if not alternatives:
            # No witness at all for this compulsory target in a training call.
            alternatives[None] = cells[0]
        axes.append((k,tuple(alternatives)))
        role = words(k)
        about = words(spec['description'])
        for value,a in alternatives.items():
            links = a.typed if a else ()
            quotes = a.quotes if a else ()
            steps = {l.step for l in links} | {q[1] for q in quotes}
            addition = extra if extra and value==extra.value else None
            if addition:
                pointer = getattr(addition,'evidence',addition)
                if pointer.step>=0:
                    steps.add(pointer.step)
            if any(s<0 or s>now for s in steps):
                raise ValueError('evidence outside prefix')
            origins.append(steps)
            latest = max(steps,default=-1)
            name_matches = [len(role & texts[j]) for j in steps]
            spec_matches = [len(about & texts[j]) for j in steps]
            f = a.features if a else (0.,)*len(cells[0].features)
            features.append((*f,int(k in c.required),int(c.transactional),int(p.movement is not None),
                int(value is None),int(bool(addition)),int(a is None),int(spec['is_categorical']),
                int(k in defaults),int(k in defaults and value==defaults[k]),
                len(steps),sum(j%2==0 for j in steps),sum(j>boundary for j in steps),
                sum(bool(prefix[j][2]) for j in steps),int(now in steps),int(boundary in steps),
                now-latest,now-boundary,len(role & texts[-1]),len(about & texts[-1]),
                max(name_matches,default=0),max(spec_matches,default=0),
                max((len(role & texts[j-1]) for j in steps if j),default=0),
                sum(j%2==0 and j>boundary for j in steps),
                int(any(l.act=='@call' and l.service==c.service for l in links)),
                int(any(l.act=='@result' and l.service==c.service for l in links))))
    # The global component can model evidence dispersed across the entire history.
    pool = [-1,*sorted(set().union(*origins))]
    anchor = np.asarray([(int(j<0),int(j>=0 and j%2==0),int(j>=0 and bool(prefix[j][2])),
                          int(j>boundary),int(j==now),now-j if j>=0 else 0) for j in pool],np.float32)
    edges = np.asarray([[step in group for step in pool] for group in origins],bool)
    return Space(d,tuple(axes),np.asarray(features,np.float32),anchor,edges)


def marginal_choice(weights,axes,parent):
    out = []
    for p in axes:
        marginal = p @ weights
        first = int(marginal.argmax())
        if np.count_nonzero(marginal==marginal[first])!=1:
            return parent
        out.append(first)
    return tuple(out)


def best_assignment(weights,axes,parent):
    """Exact MAP of a mixture of products, retaining the previous assignment on a tie.

    At a partial assignment, let each anchor maximize each remaining role independently.
    Their weighted sum bounds the score of every shared completion below this node.
    """
    n = len(axes)
    suffix = [None]*n+[np.ones_like(weights)]
    for j in reversed(range(n)):
        suffix[j] = suffix[j+1]*axes[j].max(0)
    best,choice,tied,nodes = -1.,parent,False,0

    def visit(path,mass):
        nonlocal best,choice,tied,nodes
        nodes += 1
        i = len(path)
        if i==n:
            score = mass.sum()
            if score>best:
                best,choice,tied = score,path,False
            elif score==best:
                tied = True
            return
        scores = axes[i] @ (mass*suffix[i+1])
        for j in np.argsort(-scores,kind='stable'):
            # Allow roundoff in the upper bound, including accumulation over anchors.
            if scores[j]<best*(1.-1.e-12):
                break
            if tied and scores[j]==best:
                continue
            visit((*path,int(j)),mass*axes[i][j])

    visit((),weights)
    return (parent if tied else choice),nodes


def compare(space,model):
    if not space.decision.complete:
        raise ValueError('only revise an already complete proposal')
    parent = space.targets(space.decision.values)
    if any(i<0 for i in parent):
        raise ValueError('original assignment missing from options')
    prior,axes = model.distribution(space)
    marginals = marginal_choice(prior,axes,parent)
    joint,count = best_assignment(prior,axes,parent)
    return space.select(marginals),space.select(joint),count


class AssignmentPolicy:
    """One change of argument selection after an existing method and time decision."""
    def __init__(self,policy,base,model,*,joint):
        self.policy = policy
        self.base = base
        self.model = model
        self.joint = joint

    def propose(self,prefix):
        d = self.policy.propose(prefix)
        if d is None or not d.complete:
            return d
        separate,together,_ = compare(project(self.base,prefix,d),self.model)
        return together if self.joint else separate
