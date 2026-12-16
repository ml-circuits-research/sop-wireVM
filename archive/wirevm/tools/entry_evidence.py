"""Normalize user witnesses in the current episode. Refuse competing readings."""
from calendar import day_name
from collections import defaultdict
import csv
from dataclasses import dataclass
from datetime import timedelta
import io
from zipfile import ZipFile

from .argument_sources import read_words,negative
from .discourse import surface
from .entry_lexicon import WORD,segments
from .value_frames import MONTHS,ordinal,spans


WEEK = {d.casefold():i for i,d in enumerate(day_name)}
DAY_NUMBERS = {ordinal(i):i for i in range(1,32)}
MONTH = {alias:i for i,m in enumerate(MONTHS,1) for alias in (m,m[:3])}


@dataclass(frozen=True)
class Anchor:
    value: str
    source: str
    step: int
    start: int
    end: int


def dates(words,origin):
    """Find nonoverlapping calendar dates. Refuse to borrow a month across year boundaries."""
    if origin is None or any(len(w)==4 and w.isdecimal() for w in words):
        return
    week0 = origin-timedelta(days=origin.weekday())
    taken = set()
    for (i,j),tag,value in spans(words,origin.year):
        if tag=='day':
            taken.update(range(i,j))
            yield i,j,value
    i = 0
    while i<len(words):
        if i in taken:
            i += 1
            continue
        w = words[i]
        start,j = i,i+1
        value = None
        if WORD['after'] and words[i:i+len(WORD['after'])]==tuple(WORD['after']):
            value,j = origin+timedelta(days=2),i+len(WORD['after'])
        elif w in WORD['reference']:
            value = origin
        elif w in WORD['next']:
            value = origin+timedelta(days=1)
        elif w in WORD['before']:
            value = origin-timedelta(days=1)
        elif w in WEEK:
            delta = (WEEK[w]-origin.weekday())%7
            prior = words[i-1] if i else None
            size = len(WORD['next_week'])
            if size and words[j:j+size]==tuple(WORD['next_week']):
                value,j = week0+timedelta(days=7+WEEK[w]),j+size
            elif prior in WORD['following']:
                start,value = i-1,origin+timedelta(days=delta or 7)
            elif prior in WORD['current']:
                start,value = i-1,week0+timedelta(days=WEEK[w])
            else:
                value = origin+timedelta(days=delta)
        elif w in DAY_NUMBERS:
            d = DAY_NUMBERS[w]
            month = origin.month
            if i and words[i-1] in MONTH:
                # If a month precedes an unmatched ordinal, that date is invalid.
                i += 1
                continue
            if j<len(words) and words[j] in WORD['of']:
                if j+1<len(words) and words[j+1] in MONTH:
                    month,j = MONTH[words[j+1]],j+2
                elif j+2<len(words) and words[j+1] in WORD['current'] and words[j+2] in WORD['month']:
                    j += 3
                else:
                    i += 1
                    continue
            elif j<len(words) and words[j] in MONTH:
                month,j = MONTH[words[j]],j+1
            try:
                value = origin.replace(month=month,day=d)
            except ValueError:
                pass
        if value:
            yield start,j,value.isoformat()
        i = j


def calendar_keys(keys):
    if len(keys)==1:
        return tuple(keys)
    if len(keys)!=2:
        return ()
    def labels(k):
        return set(surface(k.replace('_',' ')))|{k.replace('_','').casefold()}
    first = [k for k in keys if labels(k).intersection(WORD['lower'])]
    last = [k for k in keys if labels(k).intersection(WORD['upper'])]
    if len(first)==len(last)==1 and first!=last:
        return first[0],last[0]
    return ()


class EntryEvidence:
    def __init__(self,schema,codec,archive,*,origin):
        self.origin = origin
        self.days = set(codec.base.fields['day'])|set(codec.extra.fields['day'])
        self.roles = {(s['service_name'],f['name']):f for s in schema for f in s['slots']}
        self.dictionary = defaultdict(list)
        with ZipFile(archive) as pkg:
            for name in pkg.namelist():
                for row in csv.DictReader(io.StringIO(pkg.read(name).decode())):
                    self.dictionary[tuple(row['phrase'].split())].append(
                        (row['role'],row['value'],bool(int(row['stable']))))

    def read(self,prefix,contract,selected):
        keys = set(contract.required+contract.optional)
        opening = next((j+1 for j in reversed(range(len(prefix))) if prefix[j][2]),0)
        ordered = calendar_keys(keys & self.days)
        when = {}
        raw = defaultdict(dict)
        stable = defaultdict(dict)
        for step in range(opening,len(prefix),2):
            text,sop,_ = prefix[step]
            if not sop:
                continue
            words = surface(text)
            if ordered and not negative(words) and not set(WORD['uncertain']).intersection(words):
                literals = read_words(sop)
                for i,j,value in dates(words,self.origin):
                    if set(words[i:j])<=literals:
                        when[value] = Anchor(value,'calendar',step,i,j)
            for i,j,p in segments(text,sop):
                for k,v,kept in self.dictionary.get(p,()):
                    if k not in keys or k in selected or k in self.days:
                        continue
                    spec = self.roles[contract.service,k]
                    if spec['is_categorical'] and v not in spec['possible_values']:
                        continue
                    source = Anchor(v,'phrase',step,i,j)
                    raw[k][v] = source
                    if kept:
                        stable[k][v] = source
        calendar = {}
        if ordered and len(when)==len(ordered):
            assignment = dict(zip(ordered,sorted(when)))
            if all(k not in selected or selected[k]==v for k,v in assignment.items()):
                calendar = {k:when[v] for k,v in assignment.items() if k not in selected}
        def unopposed(groups):
            return {k:next(iter(options.values())) for k,options in groups.items() if len(options)==1}
        return calendar,unopposed(raw),unopposed(stable)


class GroundedPolicy:
    """Propose one operation with its sources, including before a service is active.

    The caller supplies an alternating observed prefix, ending in a user turn.
    An empty decision means there is no executable proposal. Even a complete
    proposal is a prediction, without permission to invoke a service.
    """
    def __init__(self,policy,evidence,*,filtered):
        self.policy = policy
        self.evidence = evidence
        self.filtered = filtered

    def propose(self,prefix):
        from .argument_sources import Decision
        if not prefix or len(prefix)%2!=1:
            raise ValueError('expected a prefix from the opening user turn through the current user')
        if any(call for _,_,call in prefix[::2]):
            raise ValueError('only a service can supply observations')
        decision = None
        if any(call for _,_,call in prefix):
            decision = self.policy.dialogue.propose(prefix)
            if decision.projection.movement==0:
                return None
        if decision is None or decision.projection.movement==1:
            projection = self.policy.global_projection(prefix)
            if projection is None:
                return None
            decision = Decision(projection,{})
        c = decision.projection.contract
        dates,raw,stable = self.evidence.read(prefix,c,decision.values)
        extra = dates | (stable if self.filtered else raw)
        if extra.keys() & decision.values.keys():
            raise ValueError('new witness replaced an existing assignment')
        return Decision(decision.projection,decision.extra|extra)
