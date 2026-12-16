"""Retrospective prefix observations. Never return a proposed tool call."""
from collections import Counter, defaultdict
from functools import lru_cache

from wirevm.tools.argument_sources import cardinals
from wirevm.tools.discourse import surface
from wirevm.tools.destinations import terms
from wirevm.tools.entry_evidence import dates
from wirevm.tools.value_frames import spans, kind

TYPES = ('boolean','day','minute','number','category','text')
BITS = ('raw_user','raw_system','user','system','raw_conversion','conversion','call',
        'stable','any_row','history','other','default','enum','converted_user','converted_system')
FLAG = {k:1 << i for i,k in enumerate(BITS)}
OBS = ('user','system','conversion','call','stable')
SOURCES = {name:FLAG[name] for name in BITS}
SOURCES.update(speech=FLAG['user']|FLAG['system'], observed=sum(FLAG[k] for k in OBS),
               raw=FLAG['raw_user']|FLAG['raw_system']|FLAG['raw_conversion']|FLAG['call']|FLAG['stable'],
               machine=FLAG['call']|FLAG['stable'])
SOURCES['linked'] = SOURCES['observed'] | FLAG['history'] | FLAG['other']
SOURCES['rows'] = SOURCES['linked'] | FLAG['any_row']
SOURCES['defaults'] = SOURCES['rows'] | FLAG['default']
SOURCES['finite'] = SOURCES['defaults'] | FLAG['enum']
COMPARISONS = ('user','system','conversion','machine','observed','history','other','any_row','default','enum','linked')


def category(spec,v):
    if v in ('True','False'):
        return 'boolean'
    if kind(v)!='other':
        return kind(v)
    if v.isdecimal():
        return 'number'
    return 'category' if spec['is_categorical'] else 'text'


@lru_cache(65536)
def reading(text,sop,origin):
    tokens = surface(text)
    counts = Counter(terms(sop)[0]) if sop else Counter()
    converted = list(cardinals(tokens))
    converted.extend((i,j,v) for (i,j),tag,v in spans(tokens,origin.year) if tag=='minute')
    converted.extend(dates(tokens,origin))
    return tokens,counts,tuple(converted)


def observe(prefix,state,d,origin):
    """Produce exact values and token sequence matches independently of evaluation labels."""
    values = defaultdict(int)
    parts = []
    for i,(text,sop,call) in enumerate(prefix):
        words,seen,converted = reading(text,sop,origin)
        speaker = 'system' if i%2 else 'user'
        parts.append((words,seen,speaker))
        for lo,hi,v in converted:
            values[v] |= FLAG['raw_conversion']
            if Counter(words[lo:hi]) <= seen:
                values[v] |= FLAG['conversion'] | FLAG['converted_'+speaker]
        if call:
            for v in call[1].values():
                values[v] |= FLAG['call']
            for r in call[2]:
                for v in r.values():
                    values[v] |= FLAG['any_row']
    for links in state.links.values():
        for v,group in links.items():
            values[v] |= FLAG['history']
            if any(l.act=='@result' for l in group):
                values[v] |= FLAG['stable']
    options = defaultdict(set)
    for k,grid in d.projection.grid.items():
        for a in grid:
            if a.value is not None:
                options[a.value].add(k)
    for k,v in d.values.items():
        options[v].add(k)
    return parts,dict(values),dict(options)


def match(parts,values,options,k,spec,default):
    """Index all evidence as value or token tuple, excluding assignments in the queried role."""
    table = values.copy()
    for v,roles in options.items():
        if roles-{k}:
            table[v] = table.get(v,0) | FLAG['other']
    if default is not None:
        table[default] = table.get(default,0) | FLAG['default']
    for v in spec['possible_values']:
        table[v] = table.get(v,0) | FLAG['enum']
    def query(v):
        mask = table.get(v,0)
        seq = surface(v)
        if not seq:
            return mask
        target = Counter(seq)
        for words,seen,who in parts:
            if seq[0] in words and any(words[i:i+len(seq)]==seq for i in range(len(words)-len(seq)+1)):
                mask |= FLAG['raw_'+who]
                if target<=seen:
                    mask |= FLAG[who]
        return mask
    return query


def compare(query,reference,population,own):
    """Exact null expectation for uniform selection among other dialogues' role occurrences."""
    hits = [0]*len(COMPARISONS)
    total = 0
    for value,count in population.items():
        n = count-own[value]
        if n:
            assert n>0
            total += n
            m = query(value)
            for j,source in enumerate(COMPARISONS):
                if m&SOURCES[source]:
                    hits[j] += n
    return query(reference),total,*hits
