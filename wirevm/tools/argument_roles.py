"""Predicate-level compatibility checks for evidence-backed questions."""
import csv
from . import dialogue,focus

with (dialogue.ROOT/'worlds/dialogue/argument-roles.csv').open() as f:
    C={r['role']:set(r['values'].split()) for r in csv.DictReader(f)}


def structure(wires,root):
    graph={w.id:w for w in wires}
    clause=graph[root]
    parts=[clause.get('verb','').casefold()]
    parts.extend('modal='+v.casefold() for v in clause.all('auxiliary') if v.casefold() in C['modal'])
    def edge(key,wid):
        w=graph.get(wid)
        if not w:
            return
        if w.type=='syntax.clause':
            parts.append(key+'='+w.get('verb','').casefold())
        else:
            parts.append(key+'='+w.type.removeprefix('syntax.'))
    for wid in clause.all('complement'):
        edge('direct',wid)
    for link in wires:
        if link.type=='syntax.relation' and link.get('from')==root:
            edge(link.get('marker','').casefold(),link.get('to'))
    return '|'.join(parts[:1]+sorted(parts[1:]))


def plural(wires):
    for w in wires:
        if w.type=='syntax.nominal':
            for v in w.all('dependent'):
                if v.casefold() in C['plural'] or (v.isdecimal() and v!='1'):
                    return True
    return False


def compatible(form,wires):
    if form['singular'] and plural(wires):
        return False
    if form['topic'] and any(w.type=='syntax.relation' and w.get('marker','').casefold() in C['topic']
                             for w in wires):
        return False
    return True


def mark(wires, requests=None):
    words=focus.tokens(wires)
    if requests is None:
        # Reproduce the original E68 archive.
        topic=bool(words&C['topic'] and words&C['singular'])
    else:
        gaps={w.id for w in wires if w.type=='syntax.nominal' and w.get('head','').casefold() in requests}
        topic=any(w.type=='syntax.relation' and w.get('marker','').casefold() in C['topic']
                  and w.get('to') in gaps for w in wires)
    return dict(singular=bool(words&C['singular']),topic=topic)
