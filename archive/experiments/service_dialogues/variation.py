"""Controlled alternate wording, with reversible typed values from the test world."""
from collections import defaultdict, Counter
from datetime import date, datetime
from functools import lru_cache
import re

from client import phrases, visible, render, respond, spoken, MARKERS
from world import FIELDS, ORIGIN, DESTINATION, OUT, BACK, SERVICE, files
from wirevm.tools.value_frames import ordinal


@lru_cache(None)
def places():
    evidence = defaultdict(Counter)
    for _, name, batch in files(('test',)):
        if name == 'schema.json':
            continue
        for d in batch:
            for turn in d['turns'][::2]:
                for f in turn['frames']:
                    if f['service'] != SERVICE:
                        continue
                    for a in f['actions']:
                        if a['act']!='INFORM' or a['slot'] not in (ORIGIN, DESTINATION):
                            continue
                        if len(a['values'])==len(a['canonical_values'])==1:
                            value, variant = a['canonical_values'][0], a['values'][0]
                            evidence[variant.casefold()][value] += 1
                            evidence[value.casefold()][value] += 1
    lookup = {k:next(iter(v)) for k,v in evidence.items() if len(v)==1}
    return lookup


def tokens(goal):
    """Use spellings from the archive, never hand-picked aliases."""
    table = places()
    variants = {}
    for k, value in goal[3].items():
        if k in (OUT,BACK):
            d = date.fromisoformat(value)
            day = ordinal(d.day)
            if int(goal[0][1],16)%2:
                text = f"the {day} of {d:%B}"
                fmt = 'the %d of %B %Y'
            else:
                text = f"{d:%B} {day}"
                fmt = '%B %d %Y'
            assert datetime.strptime(text.replace(day,str(d.day))+' 2019',fmt).date()==d
        else:
            candidates = sorted(a for a,v in table.items() if v==value and a!=value.casefold()
                                and re.fullmatch(r"[a-z]+(?:[ ,'-]+[a-z]+)*",a))
            text = candidates[int(goal[0][:4],16)%len(candidates)] if candidates else value
            if candidates:
                text = text.upper() if len(text)<=3 else text.title()
            assert table.get(text.casefold(),text)==value
        variants[k] = text
    return variants


def opening(goal, level, form):
    parts = phrases(goal,level)
    values = tokens(goal)
    order = (DESTINATION,ORIGIN,OUT,BACK) if int(goal[0][-1],16)%2 else (ORIGIN,DESTINATION,OUT,BACK)
    cues = {ORIGIN:'from',DESTINATION:'to',OUT:'leaving',BACK:'coming back on'}
    fields = visible(goal,level)
    route = ' '.join([parts['TRIP']]+[cues[k]+' '+values[k] for k in order if k in fields])
    pattern = ' '.join('['+k+']' for k in parts if k!='INFO')
    text = render(form.replace(pattern,'[ROUTE]'), {'ROUTE':route, 'INFO':parts['INFO']})
    validate(text,fields,values)
    return text


def validate(text, fields, values):
    for k in fields:
        assert re.search(r'\b'+re.escape(values[k])+r'\b', text,re.I), (text,k)
    assert '[' not in text and ']' not in text


def reply(act, goal, style):
    text, sent = respond(act, goal[3])
    values = {k:spoken(v) for k,v in goal[3].items()}
    if sent and style=='varied':
        values = tokens(goal)
        clauses = {ORIGIN:"I'm leaving from", DESTINATION:"I'm heading to",
                   OUT:"I want to leave on", BACK:"I'll be back on"}
        text = ' '.join(clauses[k]+' '+values[k]+'.' for k in sent)
    validate(text,sent,values)
    return text,sent
