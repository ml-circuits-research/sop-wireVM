"""Infer alternative names from the words people used before logged operations."""
from collections import Counter,defaultdict
from datetime import date
from math import sqrt
from pathlib import Path
import csv
import re

from .argument_sources import VOC, read_words, negative
from .discourse import surface
from .value_frames import kind

LANGUAGE = Path(__file__).resolve().parents[2]/'worlds/dialogue/entry-signals.csv'
with LANGUAGE.open(encoding='utf-8') as f:
    WORD = {row['role']:row['phrases'].split() for row in csv.DictReader(f)}


def parts(words):
    for i in range(len(words)):
        for j in range(i+1,min(len(words),i+3)+1):
            yield i,j,words[i:j]


def reliable(hits,total,prior):
    """Conservative majority in the observed sample plus enrichment over the marginal."""
    f = hits/total
    z = 1.96
    lower = (f+z*z/(2*total)-z*sqrt((f*(1-f)+z*z/(4*total))/total))/(1+z*z/total)
    return lower>max(.5,prior)


def eligible(value):
    return bool(value and kind(value)=='other' and not any(w.isdigit() for w in surface(value))
                and any(w.isalpha() for w in surface(value)))


def segments(text,sop):
    """Positive evidence only. Carry the literal offsets for the next operation."""
    literals = read_words(sop)
    offset = 0
    for part in re.split(r'[.?!;]',text):
        ws = surface(part)
        if not (negative(ws) or set(WORD['uncertain']).intersection(ws)):
            for i,j,phrase in parts(ws):
                if set(phrase)<=literals and all(w.isalpha() for w in phrase):
                    yield offset+i,offset+j,phrase
        offset += len(ws)


class ObservedNames:
    """A method does not have to appear in train, but a role must."""
    def __init__(self):
        self.counts = defaultdict(Counter)
        self.seen = Counter()
        self.count = Counter()
        self.occurrence = Counter()
        self.origin = Counter()

    def observe(self,half,utterances,contract,args):
        phrases = {p for text,sop in utterances for _,_,p in segments(text,sop)}
        days = {v for v in args.values() if kind(v)=='day'}
        if len(days)==1 and (WORD['reference'][0],) in phrases:
            self.origin.update(days)
        for role in contract.required+contract.optional:
            value = args.get(role)
            self.seen[role] += 1
            self.count[role,value] += 1
            teach = eligible(value)
            for p in phrases:
                self.occurrence[role,p,half] += 1
                if teach:
                    self.counts[role,p][value,half] += 1
        return phrases,contract.required+contract.optional,args

    def retained(self):
        # A shorter witness for the same pair subsumes a longer one.
        retained = {}
        for (role,p),hits in sorted(self.counts.items(),key=lambda x:(len(x[0][1]),x[0])):
            totals = [self.occurrence[role,p,half] for half in (0,1)]
            if not min(totals):
                continue
            for value in sorted({v for v,h in hits}):
                wins = [hits[value,h] for h in (0,1)]
                if not all(2*w>n for w,n in zip(wins,totals)):
                    continue
                if not reliable(sum(wins),sum(totals),self.count[role,value]/self.seen[role]):
                    continue
                if any((role,q,value) in retained for _,_,q in parts(p)):
                    continue
                if any(q==surface(value) for _,_,q in parts(p)):
                    continue
                retained[role,p,value] = (*wins,*totals)
        return [[k,' '.join(p),v,*counts] for (k,p,v),counts in retained.items()]

    def reference(self):
        day,n = self.origin.most_common(1)[0]
        if 2*n<=sum(self.origin.values()):
            raise ValueError('no unique reference date in training observations')
        return date.fromisoformat(day)


def independent(rows,observations,counts):
    """Leave one group of supporting dialogues out, for every co-argument value."""
    index = {(r,tuple(p.split())):v for r,p,v,*_ in rows}
    strata = defaultdict(Counter)
    for phrases,roles,args in observations:
        for role in roles:
            for p in phrases:
                value = index.get((role,p))
                if value is None:
                    continue
                for k,v in args.items():
                    if k!=role:
                        strata[role,p][k,v,args.get(role)==value]+=1
    for role,phrase,value,left,right,total_left,total_right in rows:
        groups = strata[role,tuple(phrase.split())]
        prior = counts.count[role,value]/counts.seen[role]
        stable = True
        for k,v,positive in groups:
            if not positive:
                continue
            remaining = left+right-groups[k,v,True]
            total = total_left+total_right-groups[k,v,True]-groups[k,v,False]
            if not remaining or not reliable(remaining,total,prior):
                stable = False
                break
        yield int(stable)
