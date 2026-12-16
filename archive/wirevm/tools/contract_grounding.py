"""Propose a finite-domain value from an observed relation, excluding its own role's votes."""
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from functools import lru_cache
import io
from zipfile import ZipFile

from .argument_sources import Decision, VOC, cardinals, negative, stance
from .dialogue_space import aligned
from .discourse import contracts, parse, surface
from .entry_lexicon import WORD, reliable


@dataclass(frozen=True)
class Evidence:
    value: str
    relation: str
    step: int
    start: int
    end: int
    anchor: int
    anchor_step: int


@dataclass(frozen=True)
class Support:
    hits: int
    trials: int
    roles: int


@dataclass(frozen=True)
class Grounding:
    evidence: Evidence
    support: Support

    @property
    def value(self):
        return self.evidence.value


def domain(options):
    if set(options)=={'True','False'}:
        return 'boolean'
    return 'quantity' if all(v.isdecimal() for v in options) else 'named'


def stem(word):
    return word[:-1] if len(word)>3 and word.endswith('s') else word


def anchors(text):
    blocked = VOC['generic']|VOC['quantity']|VOC['offer']
    return {stem(w) for w in surface(text.replace('_',' ')) if len(w)>=3 and w not in blocked}


@dataclass(frozen=True)
class Reading:
    tokens: tuple
    nodes: dict
    question: bool


@lru_cache(maxsize=16384)
def reading(text,sop):
    tokens = surface(text)
    wires = parse(sop) if sop else ()
    mapping = aligned(tokens,wires)
    nodes = {i:node for node,positions in mapping.items() for i,key in positions}
    question = any(w.get('form','')=='interrogative' for w in wires) or '?' in text
    return Reading(tokens,nodes,question)


def marks(r,words):
    return [i for i in sorted(r.nodes) if any(stem(r.tokens[i]).startswith(w) for w in words)]


def quantities(tokens):
    yield from cardinals(tokens)
    for i,w in enumerate(tokens):
        if w.isdecimal():
            yield i,i+1,w


def literals(tokens,values):
    for value in values:
        name = surface(value)
        if name:
            for i in range(len(tokens)-len(name)+1):
                if tokens[i:i+len(name)]==name:
                    yield i,i+len(name),value


def evidence(step,current,previous,kind,values,label,description):
    """Propose only from uniquely located syntax literals. A question may supply a role."""
    t = current.tokens
    if not current.nodes or set(WORD['uncertain']).intersection(t):
        return
    own = marks(current,label)
    names = own or marks(current,description)
    prior = marks(previous,label) if previous and previous.question else []
    if kind=='boolean':
        if own:
            sign = negative(t)
            for i in own:
                compound = 'full' if label <= {stem(t[j]) for j in own} else 'part'
                yield Evidence(str(not sign),'attribute-'+compound,step,i,i+1,i,step)
        if prior and not negative(previous.tokens):
            reply = stance(t)
            if reply is not None and reply==stance([t[i] for i in sorted(current.nodes)]):
                yield Evidence(str(reply),'answer',step,0,len(t),prior[0],step-1)
        return
    if negative(t):
        return
    options = quantities(t) if kind=='quantity' else literals(t,values)
    for start,end,v in options:
        if v not in values or not all(i in current.nodes for i in range(start,end)):
            continue
        linked = [i for i in names if not start<=i<end]
        if linked:
            i = min(linked,key=lambda p:min(abs(p-end+1),abs(p-start)))
            same = current.nodes[start]==current.nodes[i]
            adjacent = i in (end,start-1)
            scope = 'label' if own else 'description'
            how = 'adjacent' if adjacent else 'wire' if same else 'utterance'
            if same and adjacent:
                how = 'adjacent-wire'
            yield Evidence(v,scope+'-'+how,step,start,end,i,step)
        elif prior:
            yield Evidence(v,'question',step,start,end,prior[0],step-1)
        elif kind=='named':
            yield Evidence(v,'literal',step,start,end,start,step)


class Relations:
    """Names locate witnesses but are discarded from the transferable relation."""
    def __init__(self,schema,*,rotated=False):
        specs = {(s['service_name'],f['name']):f for s in schema for f in s['slots']}
        grouped = defaultdict(dict)
        for (_,key),field in sorted(specs.items()):
            values = field['possible_values']
            if values and field['is_categorical']:
                grouped[domain(values)].setdefault(key,field['description'])
        replacements = {}
        for kind,fields in grouped.items():
            keys = sorted(fields)
            for key,other in zip(keys,keys[1:]+keys[:1]):
                replacements[kind,key] = other,fields[other]
        self.roles = {}
        for c in contracts(schema):
            raw = {}
            for k in c.required+c.optional:
                field = specs[c.service,k]
                values = tuple(field['possible_values'])
                if not values or not field['is_categorical']:
                    continue
                typ = domain(values)
                name,desc = replacements[typ,k] if rotated else (k,field['description'])
                raw[k] = typ,values,anchors(name),anchors(desc)
            counts = Counter(w for _,_,label,desc in raw.values() for w in label|desc)
            unique = {w for w,n in counts.items() if n==1}
            self.roles[c.name] = {k:(typ,opts,label & unique,desc & unique)
                                  for k,(typ,opts,label,desc) in raw.items()}

    def candidates(self,prefix,c):
        start = next((i+1 for i in reversed(range(len(prefix))) if prefix[i][2]),0)
        choices = defaultdict(dict)
        for i in range(start,len(prefix),2):
            current = reading(*prefix[i][:2])
            prior = reading(*prefix[i-1][:2]) if i>start else None
            for k,spec in self.roles[c.name].items():
                for e in evidence(i,current,prior,*spec):
                    role = 'required' if k in c.required else 'optional'
                    signature = '/'.join((spec[0],role,e.relation))
                    choices[k][e.value] = Evidence(e.value,signature,e.step,e.start,e.end,e.anchor,e.anchor_step)
        return {k:next(iter(v.values())) for k,v in choices.items() if len(v)==1}


class Votes:
    def __init__(self):
        self.counts = defaultdict(Counter)

    def observe(self,half,events):
        """At most one vote for each relation and role per dialogue, including omissions."""
        hits = {}
        for choices,args in events:
            for k,e in choices.items():
                key = e.relation,k
                hits[key] = hits.get(key,True) and e.value==args.get(k)
        for (relation,key),correct in hits.items():
            self.counts[relation][key,half,int(correct)] += 1

    def rows(self):
        for relation,counts in sorted(self.counts.items()):
            for (key,half,hit),n in sorted(counts.items()):
                yield relation,key,half,hit,n

    @classmethod
    def load(cls,path):
        votes = cls()
        with ZipFile(path) as z:
            for name in z.namelist():
                for r in csv.DictReader(io.StringIO(z.read(name).decode())):
                    votes.counts[r['relation']][r['role'],int(r['half']),int(r['correct'])] = int(r['votes'])
        return votes

    def support(self,relation,excluded):
        roles = set()
        totals,hits = [0,0],[0,0]
        for (k,half,y),n in self.counts.get(relation,{}).items():
            if k!=excluded:
                roles.add(k)
                totals[half] += n
                hits[half] += n*y
        if (len(roles)>=2 and all(2*h>n for h,n in zip(hits,totals))
                and reliable(sum(hits),sum(totals),0)):
            return Support(sum(hits),sum(totals),len(roles))


class ContractGrounding:
    def __init__(self,schema,votes,*,rotated=False):
        self.signals = Relations(schema,rotated=rotated)
        self.votes = votes

    def read(self,prefix,c,assigned):
        found = {}
        for k,e in self.signals.candidates(prefix,c).items():
            if k not in assigned:
                count = self.votes.support(e.relation,k)
                if count:
                    found[k] = Grounding(e,count)
        return found


class ContractPolicy:
    """Wrap the existing proposal. New witnesses are confined to service entry."""
    def __init__(self,base,grounding):
        self.base = base
        self.grounding = grounding

    def propose(self,prefix):
        d = self.base.propose(prefix)
        if d is None or d.projection.movement is not None:
            return d
        extra = self.grounding.read(prefix,d.projection.contract,d.values)
        return Decision(d.projection,d.extra|extra)
