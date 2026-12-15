"""Evidence in already observed exchanges and the public operation contract."""
import csv
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .destinations import terms
from .discourse import surface
from .effects import boolean_anchors

LANGUAGE = Path(__file__).resolve().parents[2]/'worlds/dialogue/argument-language.csv'
with LANGUAGE.open(encoding='utf-8') as f:
    WORDS = {r['group']:r['terms'].split() for r in csv.DictReader(f)}
NUMBERS = {w:i for i,w in enumerate(WORDS['units'])}
NUMBERS.update({w:i*10 for i,w in enumerate(WORDS['tens'],2)})
VOC = {k:frozenset(v) for k,v in WORDS.items()}


def cardinals(words):
    """Single and compound cardinals below one hundred. No substring matches."""
    i = 0
    while i<len(words):
        j = i+1
        if words[i] in NUMBERS:
            n = NUMBERS[words[i]]
            if n>=20 and j<len(words) and 0<NUMBERS.get(words[j],0)<10:
                n += NUMBERS[words[j]]
                j += 1
            yield i,j,str(n)
        i = j


@lru_cache(8192)
def read_words(sop):
    return frozenset(terms(sop)[0])


def negative(words):
    return bool(VOC['negate'].intersection(words) or 't' in words)


def stance(words):
    group = set(words)
    if not words or VOC['revise'] & group:
        return None
    if words[0] in VOC['no']:
        return False
    if negative(words):
        return False if not VOC['yes'] & group else None
    if (VOC['yes'] | VOC['accept']) & group:
        return True
    return None


@dataclass(frozen=True)
class Witness:
    value: str
    kind: str
    step: int


class Sources:
    def __init__(self,schema):
        self.defaults = {(s['service_name'],m['name']):{k:v for k,v in m['optional_slots'].items()
                         if v!='dontcare'} for s in schema for m in s['intents']}
        self.fields = {s['service_name']:{f['name']:f for f in s['slots']} for s in schema}
        anchors = boolean_anchors({s:{k:f['description'] for k,f in fields.items()}
                                   for s,fields in self.fields.items()})
        self.keys = {}
        for service,fields in self.fields.items():
            for k,f in fields.items():
                if set(f['possible_values'])=={'True','False'}:
                    label = surface(k.replace('_',' '))
                    # Descriptions may also mention the domain or action. Prefer the role noun.
                    self.keys[service,k] = {w for w,owner in anchors[service].items()
                                            if owner==k and w in label and w not in VOC['offer']}
                    self.keys[service,k].add(label[-1])

    def exchanges(self,prefix,service,k):
        """Latest mention first. Each reply belongs only to its preceding statement."""
        keys = self.keys[service,k]
        for i in range(len(prefix)-2,0,-2):
            text,sop,call = prefix[i]
            if call:
                break
            words = surface(text)
            if not keys.intersection(words):
                continue
            reply,answer,_ = prefix[i+1]
            yield i,words,surface(reply),sop,answer,text

    def polarity(self,prefix,service,k):
        for i,words,reply,sop,answer,text in self.exchanges(prefix,service,k):
            keys = self.keys[service,k]
            if not keys & read_words(sop) or not read_words(answer):
                return None
            agreed = stance(reply)
            if agreed is None or stance([w for w in reply if w in read_words(answer)])!=agreed:
                return None
            clauses = [surface(part) for part in re.split(r'[.,;?!]',text)
                       if keys.intersection(surface(part))]
            signs = {negative(clause) for clause in clauses}
            if len(signs)!=1 or not signs.issubset({negative(words)}):
                return None
            neg = signs.pop()
            question = ('?' in text and bool(VOC['offer'].intersection(words))
                        and not VOC['confirm'].intersection(words) and not neg)
            if question:
                return Witness(str(agreed),'answer',i+1)
            # A refusal of a summary does not identify which component is wrong.
            if agreed and not (VOC['revise'].intersection(reply) or keys.intersection(reply)):
                return Witness(str(not neg),'summary',i)
            return None
        return None

    def quantity(self,service,k,text,sop):
        """A single number immediately followed by a unit in this role's public definition."""
        field = self.fields[service][k]
        tags = set(surface(k.replace('_',' ')+' '+field['description']))
        if not VOC['quantity'].intersection(surface(k.replace('_',' '))):
            return None
        units = tags-(VOC['generic'] | VOC['quantity'])
        if tags & VOC['money']:
            units = set(VOC['money'])
        units.update(w[:-1] for w in list(units) if w.endswith('s'))
        words = surface(text)
        in_reading = read_words(sop)
        candidates = list(cardinals(words))
        candidates.extend((i,i+1,w) for i,w in enumerate(words) if w.isdecimal())
        options = set(field['possible_values'])
        found = set()
        for i,j,n in candidates:
            if j==len(words) or words[j] not in units or not set(words[i:j+1])<=in_reading:
                continue
            if i and (words[i-1] in NUMBERS or words[i-1].isdigit()):
                continue
            if not options or n in options:
                found.add(n)
        if len(found)==1:
            return found.pop()
        return None

    def fill(self,prefix,projection):
        """Additional witnesses for previously unassigned coordinates. No service is called."""
        c = projection.contract
        if not c or not c.transactional or len(prefix)<3:
            return {}
        user,reply,_ = prefix[-1]
        text,sop,obs = prefix[-2]
        if obs or not sop or not reply or stance(surface(user)) is not True:
            return {}
        if stance([w for w in surface(user) if w in read_words(reply)]) is not True:
            return {}
        start = next((j for j in range(len(prefix)-2,0,-2) if prefix[j][2]),-1)
        defaults = self.defaults[c.name]
        added = {}
        for k in c.required+c.optional:
            if k in projection.values:
                continue
            default = defaults.get(k)
            if (c.service,k) in self.keys:
                signal = self.polarity(prefix,c.service,k)
                if signal:
                    added[k] = signal
                elif default in ('True','False') and not any(
                        self.keys[c.service,k].intersection(surface(row[0])) for row in prefix[start+1:]):
                    added[k] = Witness(default,'implicit',-1)
                continue
            if default and not default.isdecimal() and set(surface(default))<=read_words(sop):
                w = surface(default)
                if w and any(surface(text)[i:i+len(w)]==w for i in range(len(surface(text)))):
                    added[k] = Witness(default,'quoted',len(prefix)-2)
                    continue
            value = self.quantity(c.service,k,text,sop)
            if value is not None:
                added[k] = Witness(value,'quantity',len(prefix)-2)
        return added


@dataclass(frozen=True)
class Decision:
    projection: object
    extra: dict

    @property
    def values(self):
        return {**self.projection.values,**{k:s.value for k,s in self.extra.items()}}

    @property
    def complete(self):
        c = self.projection.contract
        return c is not None and set(c.required)<=self.values.keys()


class Dialogue:
    """Proposal and delivery are disjoint actions. Only a stay can use the prior result."""
    def __init__(self,interpreter,schema,session=None,maps=None):
        self.interpreter = interpreter
        self.sources = Sources(schema)
        self.session = session
        self.maps = maps

    def propose(self,prefix):
        projection = self.interpreter.propose(prefix)
        return Decision(projection,self.sources.fill(prefix,projection))

    @staticmethod
    def deliver(movement,session,maps,obs):
        if movement!=0 or not obs:
            return None
        session.bot.reset()
        session.index = maps[obs['service']]
        session.attach(obs['rows'],obs['visible'])
        return session.ask(obs['utterance'])

    def turn(self,prefix):
        from .effects import revealed
        decision = self.propose(prefix)
        if len(prefix)<2 or self.session is None:
            return decision,None
        text,_,call = prefix[-2]
        if not call or not call[2]:
            return decision,None
        service = call[0][0]
        obs = dict(service=service,rows=call[2],utterance=prefix[-1][0],
                   visible=revealed(call[2],self.sources.fields[service],text))
        return decision,self.deliver(decision.projection.movement,self.session,self.maps,obs)
