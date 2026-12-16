"""Learn conventional values from calls, then interpret replies relative to the agent's own action."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from enum import Enum

import numpy as np
import torch

from .discourse import surface, words
from .entry_lexicon import reliable
from .intervention import Kind
from .reply_binding import literals,Source
from .result_focus import speech
from .value_frames import kind

LIMIT=8


class Form(str,Enum):
    DAY='day'
    MINUTE='minute'
    BOOLEAN='boolean'
    NUMBER='number'
    TEXT='text'


class Channel(str,Enum):
    TABLE='table'
    PUBLIC='public'
    COUNT='count'
    DATE='date'
    TIME='time'
    STANCE='stance'


def form(v):
    if v in ('True','False'):
        return Form.BOOLEAN.value
    if v.isdecimal():
        return Form.NUMBER.value
    tag=kind(v)
    return Form.TEXT.value if tag=='other' else tag


def segments(tokens):
    for i in range(len(tokens)):
        for j in range(i+1,min(len(tokens),i+LIMIT)+1):
            if not tokens[j-1]:
                break
            yield i,j,tokens[i:j]


@dataclass(frozen=True)
class Match:
    value: str
    channel: str
    start: int
    stop: int
    support: int = 0
    total: int = 0


class Associations:
    def __init__(self,entries,uses):
        self.entries=entries
        self.uses=uses
        self.forms=defaultdict(Counter)
        self.roles=defaultdict(set)
        self.by_word=defaultdict(Counter)
        for (key,v),n in uses.items():
            tag=form(v)
            self.forms[key][tag]+=n
            self.roles[v].add(key)
            for w in words(key):
                self.by_word[w][tag]+=n

    @classmethod
    def learn(cls,episodes,*,initial=False):
        counts=Counter()
        background=Counter()
        paired=defaultdict(Counter)
        uses=Counter()
        n=0
        for messages,arguments in episodes:
            seen={p for t,sop in messages for _,_,p in segments(speech(t,sop))}
            values=set(arguments.values())
            n+=1
            background.update(values)
            uses.update(arguments.items())
            counts.update(seen)
            for p in seen:
                paired[p].update(values)
        entries={}
        for p,observations in sorted(paired.items(),key=lambda x:(len(x[0]),x[0])):
            total=counts[p]
            if total<4:
                continue  # Even unanimous support below four has a Wilson lower bound under one half.
            winners=[(v,k) for v,k in observations.items()
                     if reliable(k,total,background[v]/n)]
            if len(winners)!=1:
                continue
            v,hits=winners[0]
            if p==surface(v) or any(q in entries and entries[q][0]==v for _,_,q in segments(p)):
                continue
            if not initial and (kind(v)=='day' or any(q==p for _,_,q in segments(surface(v)))):
                continue
            entries[p]=(v,hits,total)
        return cls(entries,uses)

    def describe(self,k,v):
        if v is None:
            return (0,)*(len(Form)+6)
        exact=self.forms.get(k,{})
        related=Counter()
        for w in words(k):
            related.update(self.by_word.get(w,{}))
        roles=self.roles.get(v,())
        tag=form(v)
        return (*(tag==t for t in Form),self.uses[k,v],len(roles),
                max((len(words(r)&words(k)) for r in roles),default=0),
                exact.get(tag,0),sum(exact.values()),related[tag]/max(1,sum(related.values())))

    def resolve(self,reply,spec,origin,learned=True):
        t,sop=reply
        mentions=defaultdict(list)
        public=defaultdict(list)
        for v in spec['possible_values']:
            public[surface(v)].append(v)
        def add(item):
            if not spec['is_categorical'] or item.value in spec['possible_values']:
                mentions[item.value].append(item)
        for i,j,p in segments(speech(t,sop)):
            for v in public.get(p,()):
                add(Match(v,Channel.PUBLIC.value,i,j))
            if learned and p in self.entries:
                v,hits,total=self.entries[p]
                add(Match(v,Channel.TABLE.value,i,j,hits,total))
        for v,source,i,j in literals(t,sop,origin):
            if source in (Source.COUNT,Source.DATE,Source.TIME,Source.STANCE):
                add(Match(v,source.name.lower(),i,j))
        return mentions


@dataclass(frozen=True)
class Alternatives:
    role: str
    turn: int
    values: tuple
    sources: tuple
    features: np.ndarray

    def select(self,scores):
        if scores.shape!=(len(self.values),) or not np.isfinite(scores).all():
            raise ValueError('a score per interpretation is required')
        best=np.flatnonzero(scores==scores.max())
        return int(best[0]) if len(best)==1 else 0


def proposals(policy,table,messages,actions,d,learned=True):
    """Keep existing assignments or ground a replacement in the elicited reply."""
    contract=d.projection.contract
    if len(messages)!=len(actions)+1:
        raise ValueError('one observation per action plus the opening')
    if contract.transactional or not actions or any(a.kind!=Kind.REQUEST for a in actions):
        return
    previous={}
    for t,a in enumerate(actions,1):
        if a.service==contract.service:
            previous.update({k:t for k in a.fields})
    source=policy.base.policy.dialogue.sources
    origin=policy.base.evidence.origin
    current=d.values
    for k in contract.required+contract.optional:
        if k not in previous:
            continue
        index=previous[k]
        ask=actions[index-1]
        reply=messages[index]
        spec=source.fields[contract.service][k]
        found=table.resolve(reply,spec,origin,learned)
        old=current.get(k)
        if not found.keys()-{old}:
            continue
        choices=(old,*sorted(found.keys()-{old}))
        support=tuple(tuple(found.get(v,())) for v in choices)
        seq=surface(reply[0])
        old_text=surface(old) if old else ()
        candidates={a.value for a in d.projection.grid[k]}
        nearby=words(k)|words(spec['description'])
        prior=set().union(*(set(surface(t)) for t,_ in messages[:index]))
        later=set().union(*(set(surface(t)) for t,_ in messages[index+1:]))
        base=(k in contract.required,len(previous),len(ask.fields),len(actions)-index,len(seq),
              len(choices),old is not None,len(candidates),len(spec['possible_values']),
              len(words(k)&set(seq)),len(nearby&set(seq)),*table.describe(k,old))
        features=[]
        for i,(v,witnesses) in enumerate(zip(choices,support)):
            phrase=surface(v) if v else ()
            mentions=set(phrase)
            context=set()
            for w in witnesses:
                context.update(seq[max(0,w.start-2):w.start])
                context.update(seq[w.stop:w.stop+2])
            row=(*base,i==0,v is not None and v in candidates,
                 any(v==x for key,x in current.items() if key!=k),
                 len(mentions&prior),len(mentions&later),len(mentions&set(seq)),
                 len(mentions&set(old_text)),len(context&nearby),len(phrase),len(witnesses),
                 max((w.stop-w.start for w in witnesses),default=0),
                 max((w.support for w in witnesses),default=0),
                 max((w.support/w.total for w in witnesses if w.total),default=0),
                 any(old_text and seq[w.start:w.stop]==old_text for w in witnesses),
                 *(any(w.channel==ch for w in witnesses) for ch in Channel),
                 *table.describe(k,v))
            features.append(row)
        yield Alternatives(k,index,choices,support,np.asarray(features,dtype=np.float32))


class Interpreted:
    def __init__(self,view,table,model,learned=True):
        self.view,self.table,self.model,self.learned=view,table,model,learned

    @torch.inference_mode()
    def assignments(self,messages,actions,d):
        fields=list(proposals(self.view.policy,self.table,messages,actions,d,self.learned))
        values=d.values.copy()
        trace={}
        if fields:
            x=torch.from_numpy(np.concatenate([f.features for f in fields]))
            scores=self.model(x).numpy()
            for f in fields:
                n=len(f.values)
                j=f.select(scores[:n])
                scores=scores[n:]
                if j:
                    assert f.sources[j] and f.values[j] is not None
                    values[f.role]=f.values[j]
                    trace[f.role]=(f.turn,f.sources[j])
            assert not len(scores)
        return values,trace

    def observe(self,messages,actions):
        if not actions or any(a.kind!=Kind.REQUEST for a in actions):
            return self.view.observe(messages,actions)
        opts=self.view.project(messages)
        revisions={}
        for d in opts.decisions:
            values,trace=self.assignments(messages,actions,d)
            if trace:
                revisions[d.projection.contract.name]=values
        return self.view.menu(messages,actions,opts,revisions)
