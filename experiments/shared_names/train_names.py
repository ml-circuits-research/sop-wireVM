"""Role-free name learning from user statements preceding first calls."""
from collections import Counter,defaultdict
from pathlib import Path
import csv
import json
import os
from functools import lru_cache

from binder import side
from prefixes import source,read,sha
from wirevm.tools.discourse import surface
from wirevm.tools.entry_lexicon import parts,reliable,segments
from wirevm.tools.argument_sources import cardinals
from wirevm.tools.destinations import terms

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['NDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())
HEADER = ('expression','meaning','left_hits','right_hits','left_count','right_count','role_names','services')


@lru_cache(65536)
def mentions(text,sop):
    if not sop:
        return frozenset()
    tokens = Counter(terms(sop)[0])
    return frozenset(p for _,_,p in segments(text,sop) if Counter(p)<=tokens)


def contains(tokens,part):
    return any(tokens[i:i+len(part)]==part for i in range(len(tokens)-len(part)+1))


def contexts(text,sop,part):
    words = surface(text)
    if not part or not sop or not Counter(part)<=Counter(terms(sop)[0]):
        return
    for i in range(len(words)-len(part)+1):
        if words[i:i+len(part)]==part:
            j = i+len(part)
            yield words[i-1] if i else '',words[j] if j<len(words) else ''


def train(paired):
    _,series = source('train')
    syntax,info = read(series)
    ref = json.loads((HERE.parent/'first_operation/train.json').read_bytes())
    assert info==ref['readings']
    prior,total = Counter(),Counter()
    links = defaultdict(Counter)
    for uid,turns in series:
        t = next(i for i,(_,obs) in enumerate(turns) if obs)
        name,values = turns[t][1][:2]
        user = [text for text,_ in turns[:t:2]]
        phrases = set().union(*(mentions(s,syntax[s]) for s in user))
        h = side(uid)
        total.update((p,h) for p in phrases)
        prior.update(set(values.values()))
        for v in set(values.values()):
            seq = surface(v)
            if (not seq or v in ('True','False','dontcare')
                    or not (v.isdecimal() or all(w.isalpha() for w in seq))
                    or any(contains(surface(s),seq) for s in user)):
                continue
            for p in phrases:
                if v.isdecimal():
                    if list(cardinals(p))!=[(0,len(p),v)]:
                        continue
                elif contains(seq,p):
                    continue
                links[p,v][h] += 1
    wins = defaultdict(dict)
    for (p,v),hits in links.items():
        trials = (total[p,0],total[p,1])
        if all(hits[h]*2>trials[h] for h in (0,1)) and reliable(sum(hits.values()),sum(trials),prior[v]/len(series)):
            wins[p][v] = (hits[0],hits[1],*trials)
    literal,variants = defaultdict(set),defaultdict(set)
    meanings = {v for cand in wins.values() for v in cand}
    roles,services = defaultdict(set),defaultdict(set)
    for uid,turns in series:
        t = next(i for i,(_,obs) in enumerate(turns) if obs)
        name,values = turns[t][1][:2]
        user = [text for text,_ in turns[:t:2]]
        if paired:
            for k,v in values.items():
                if v in meanings:
                    for s in user:
                        literal[k,v].update(contexts(s,syntax[s],surface(v)))
        for p in set().union(*(mentions(s,syntax[s]) for s in user)) & wins.keys():
            for k,v in values.items():
                if v in wins[p] and not any(contains(surface(s),surface(v)) for s in user):
                    roles[p,v].add(k)
                    services[p,v].add(name[0])
                    if paired:
                        for s in user:
                            if p in mentions(s,syntax[s]):
                                variants[p,v,k].update(contexts(s,syntax[s],p))
    kept = {}
    for p in sorted(wins,key=lambda p:(len(p),p)):
        if len(wins[p])!=1:
            continue
        (v,support), = wins[p].items()
        if len(roles[p,v])<2 or len(services[p,v])<2 or any(kept.get(q)==v for _,_,q in parts(p)):
            continue
        if paired and sum(bool(literal[k,v]&variants[p,v,k]) for k in roles[p,v])<2:
            continue
        kept[p]=v
    rows = [(' '.join(p),v,*wins[p][v],' '.join(sorted(roles[p,v])),' '.join(sorted(services[p,v])))
            for p,v in kept.items()]
    assert 0<len(rows)<=999
    table = OUT/('names.csv' if paired else 'associations.csv')
    with table.open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(HEADER)
        w.writerows(rows)
    assert len(table.read_bytes().splitlines())==len(rows)+1
    summary = dict(protocol=PLAN,reader=info,dialogues=len(series),links=len(rows),
                   sha256=sha(table.read_bytes()),size=table.stat().st_size)
    if paired:
        summary['substitution'] = sha((HERE/'substitution.md').read_bytes())
        (HERE/'training.json').write_text(json.dumps(summary,indent=2)+'\n')
    else:
        assert summary==json.loads((HERE/'associations.json').read_bytes())
    print(summary,flush=True)


if __name__=='__main__':
    train(False)
    train(True)
