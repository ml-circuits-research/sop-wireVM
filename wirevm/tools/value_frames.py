"""Optional typed interpretation of numeric values with explicit units and a year.

This does not choose an operation, infer a missing calendar from the current
session, or authorize any binding. It supplies competing source links.
"""
from calendar import month_name
from collections import Counter, defaultdict
from datetime import date, time
from functools import lru_cache

from . import discourse as m
from .dialogue_space import pieces

MONTHS = tuple(name.casefold() for name in month_name[1:])


def kind(value):
    try:
        if len(value) == 10 and date.fromisoformat(value).isoformat() == value:
            return 'day'
        if len(value) == 5 and time.fromisoformat(value).isoformat('minutes') == value:
            return 'minute'
    except ValueError:
        pass
    return 'other'


def units(counts):
    forms = defaultdict(set)
    years = set()
    for _, field, value in counts:
        tag = kind(value)
        forms[field].add(tag)
        if tag == 'day':
            years.add(int(value[:4]))
    return ({k: next(iter(v)) for k, v in forms.items() if len(v) == 1 and 'other' not in v},
            next(iter(years)) if len(years) == 1 else None)


def ordinal(n):
    suffix = 'th' if n in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return str(n)+suffix


@lru_cache(maxsize=8)
def surfaces(year):
    table = {}
    if year is not None:
        for month, word in enumerate(MONTHS, 1):
            for n in range(1, 32):
                try:
                    value = date(year, month, n).isoformat()
                except ValueError:
                    continue
                for day in (ordinal(n), str(n)):
                    for name in (word, word[:3]):
                        table[name, day] = 'day', value
    for h in range(24):
        hour = str(h % 12 or 12)
        unit = 'am' if h < 12 else 'pm'
        for minute in range(60):
            value = time(h, minute).isoformat('minutes')
            mm = str(minute).zfill(2)
            table[hour, mm, unit] = 'minute', value
            table[hour, mm+unit] = 'minute', value
            if not minute:
                table[hour, unit] = 'minute', value
                table[hour+unit,] = 'minute', value
    return table


def spans(words, year):
    """Return nonoverlapping offsets. Never rewrite an explicitly different year."""
    table = surfaces(year)
    i = 0
    while i < len(words):
        for width in (3, 2, 1):
            j = i+width
            if j > len(words):
                continue
            match = table.get(words[i:j])
            if match:
                tag, value = match
                if tag == 'day':
                    neighbors = words[max(0, i-1):i]+words[j:j+1]
                    if any(len(w) == 4 and w.isdecimal() for w in neighbors):
                        continue
                yield (i, j), tag, value
                i = j
                break
        else:
            i += 1


class Codec:
    def __init__(self, types, allowed, year):
        self.fields = defaultdict(list)
        for field in sorted(allowed):
            if field in types:
                self.fields[types[field]].append(field)
        self.year = year

    def links(self, step, utterance, sop, speaker):
        if not sop:
            return ()
        words = m.surface(utterance)
        found = list(spans(words, self.year))
        if not found:
            return ()
        literals = Counter(t for w in m.parse(sop) for _, v in w.strings() for t in pieces(v))
        links = []
        for (i, j), tag, value in found:
            if not Counter(words[i:j]) <= literals:
                continue
            fields = self.fields[tag]
            for k in fields:
                links.append(m.Link(step, '', speaker, k, value, (i, j), 1./len(fields)))
        return tuple(links)
