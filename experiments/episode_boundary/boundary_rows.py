"""Join the sealed proposals to recorded outcomes and isolate earlier value overlap."""
from collections import defaultdict
import json
import re

from freeze_boundary import HERE,PREV,OUT,ARMS,DESIGN,load,raw,sha,source,previous
from score_entry import HEAD as PRIOR,rows_from
from wirevm.tools.discourse import contracts

KEYS = ('dialogue','turn','goal','move','call','first','old_value','repeated','obstacle')
COLS = ('method','right','ready','exact','transaction')
HEADER = KEYS+tuple(arm+'_'+field for arm in ARMS for field in COLS)
CAUSE = ('other_turn','exact','stay','no_candidate','other_method','missing_key','wrong_value',
         'extra_new_only','extra_other')


def norm(text):
    return ' '+' '.join(re.findall(r'\w+',str(text).casefold()))+' '


def prior_rows(split):
    prior = load(PREV/'results.json')[split]
    rows = rows_from('grounded-entry-'+split,prior['manifest'],PRIOR)
    return {(r['dialogue'],r['turn']): r for r in rows}


def rate(methods,prediction,target):
    if not prediction:
        return [0]*len(COLS)
    method,values = prediction
    c = methods[tuple(method)]
    assert values.keys()<=set(c.required+c.optional)
    match = bool(target and c.name==target[0])
    ready = set(c.required)<=values.keys()
    exact = ready and match and values==target[1]
    return list(map(int,[True,match,ready,exact,c.transactional]))


def cause(row,target,actual):
    if not target:
        return 'other_turn'
    method,right,_,exact,_ = actual
    if exact:
        return 'exact'
    if not method:
        return 'stay' if row['move']==0 else 'no_candidate'
    if not right:
        return 'other_method'
    values = previous(row)[1]
    expected = target[1]
    if expected.keys()-values.keys():
        return 'missing_key'
    if any(values[k]!=v for k,v in expected.items()):
        return 'wrong_value'
    assert values.keys()-expected.keys()
    return 'extra_other' if row['base'].keys()-expected.keys() else 'extra_new_only'


def ledger(split):
    data = (OUT/(split+'.json')).read_bytes()
    frozen = load(HERE/'frozen.json')
    assert frozen['protocol']==DESIGN and frozen[split]['sha256']==sha(data)
    assert frozen['previous']==sha((PREV/'frozen.json').read_bytes())
    schema,series = source(split)
    methods = {c.name:c for c in contracts(schema)}
    turns = dict(series)
    prior = prior_rows(split)
    groups = defaultdict(set)
    for n,dialogue in series:
        for j in range(0,len(dialogue),2):
            records = dialogue[j+1][1]
            if prior[n,j]['goal']==1:
                groups[dialogue[j][0]].add((n,records[0]))
    different = {t for t,g in groups.items() if len({x for x,_ in g})>1 and len({y for _,y in g})>1}
    results = []
    for (n,steps),(other,projected) in zip(raw(split),json.loads(data),strict=True):
        assert n==other and len(steps)*2==len(turns[n])
        alternatives = dict(projected)
        old = set()
        start = 0
        for j,original in enumerate(steps):
            i = j*2
            r = prior.pop((n,i))
            assert r['move']==original['move'] and (r['move']==1)==(i in alternatives)
            variants = alternatives.get(i,[previous(original)]*len(ARMS))
            assert len(variants)==len(ARMS) and variants[0]==previous(original)
            text = turns[n][i][0]
            target = turns[n][i+1][1]
            scores = [rate(methods,a,target) for a in variants]
            assert scores[0][2:4]==[r['filtered_full'],r['filtered_exact']]
            assert bool(r['call'])==bool(target)
            carry = repeated = False
            if r['goal']==1:
                recent = [norm(t) for t,_ in turns[n][start:i+1]]
                carry = any(v in old and all(v not in t for t in recent) for v in map(norm,target[1].values()))
                repeated = text in different
            code = CAUSE.index(cause(original,target,scores[0]))
            values = [r[k] for k in KEYS[:6]]+[int(carry),int(repeated),code]+sum(scores,[])
            results.append(dict(zip(HEADER,values,strict=True)))
            if target:
                for record in (target[1],*target[2]):
                    old.update(map(norm,record.values()))
                start = i+2
    assert not prior
    return results
