"""Count reachable losses using only published integer traces and parent choices."""
from collections import Counter,defaultdict
from itertools import groupby
import argparse
import json

from probe import TYPES,SOURCES,COMPARISONS,BITS
from trace import q,PLAN,PARENT,HERE,STORE,COLUMNS,HEAD,eligible,rows_from,publish

LEVELS = ('speech','conversion','machine','observed','raw','linked','rows','defaults','finite','unlimited')


def fields(records):
    n = len(records)
    masks = [r['mask'] for r in records]
    available = {k:sum(bool(m&v) for m in masks) for k,v in SOURCES.items()}
    compare = [r for r in records if r['population']]
    null = {}
    for k in COMPARISONS:
        p = sum(bool(r['mask']&SOURCES[k]) for r in compare)
        e = sum(r['null_'+k]/r['population'] for r in compare)
        null[k] = [p,round(e,3)]
    types = {}
    for i,key in enumerate(TYPES):
        subset = [r for r in records if r['type']==i]
        types[key] = dict(n=len(subset),filled=sum(bool(r['mask']&SOURCES['observed']) for r in subset),
                          required=sum(r['required'] for r in subset),
                          roles=len(set(r['field'] for r in subset)))
    return dict(n=n,available=available,types=types,compared=len(compare),control=null)


def summarize(split,rows):
    previous = q.load(PARENT/'results.json')[split]
    steps = rows_from('joint-transition-'+split,previous['manifest'],HEAD)
    gaps = eligible(split)
    missing = defaultdict(list)
    seen = set()
    for r in rows:
        key = r['dialogue'],r['turn']
        assert key in gaps and (*key,r['field']) not in seen
        seen.add((*key,r['field']))
        assert 0<=r['type']<len(TYPES) and 0<=r['mask']<2**len(BITS) and r['required'] in (0,1)
        assert all(0<=r['null_'+s]<=r['population'] for s in COMPARISONS)
        missing[key].append(r)
    assert {key:len(v) for key,v in missing.items()}==gaps
    first,stages = Counter(),defaultdict(list)
    counts = {level:Counter() for level in LEVELS}
    fixed = Counter()
    opened = Counter()
    rc = 0
    for uid,turns in groupby(steps,lambda r:r['dialogue']):
        losses = []
        can_open = set(LEVELS)
        unchanged = set(LEVELS)
        for step in turns:
            key = uid,step['turn']
            y,a = step['target'],step['scores_index']
            hit = (y>=2 and y==a) if y else a<2
            if hit:
                assert key not in missing
                continue
            deficit = missing.pop(key,[])
            if deficit:
                assert y==1 and step['nominated']
                valid = {s for s in LEVELS if s=='unlimited' or all(r['mask']&SOURCES[s] for r in deficit)}
                name='missing_value'
                stage = 'entry' if step['first'] else 'switch' if step['goal']==1 else 'local'
                assert step['first'] or step['goal']>=1
                stages[stage].extend(deficit)
                for s in valid:
                    counts[s]['all'] += 1
                    counts[s][stage] += 1
                can_open &= valid
                if step['scores_method']:
                    unchanged &= valid
                else:
                    unchanged.clear()
            else:
                name = ('extra_call' if not y else 'missing_method' if not step['nominated']
                        else 'other_combination' if y==1 else 'ready')
                if name=='missing_method':
                    can_open.clear()
                unchanged.clear()
            if not losses:
                first[name] += 1
                if deficit:
                    stages['first_loss'].extend(deficit)
                    first['first_'+stage] += 1
                    for s in valid:
                        counts[s]['first_loss'] += 1
                        counts[s]['first_'+stage] += 1
                        counts[s]['first_same_method'] += step['scores_method']
            losses.append(name)
        if not losses:
            rc += 1
        opened.update(sorted(can_open))
        fixed.update(sorted(unchanged))
    assert not missing and rc==previous['complete']['totals'][1]
    assert sum(first[k] for k in ('extra_call','missing_method','other_combination','ready','missing_value'))+rc==previous['dialogues']
    prev = q.load(PARENT/'coverage.json')[split]
    assert opened['unlimited']==prev['ceilings']['with_all_values']
    assert counts['unlimited']['all']==prev['calls']['missing_value']
    assert set(counts)==set(opened)==set(fixed)
    assert all(rc<=fixed[k]<=opened[k] for k in LEVELS)
    return dict(first=first,coverage=counts,original=rc,at_fixed_method=fixed,perfect_choices=opened,
                baseline_perfect_grid=prev['ceilings']['with_grid'],fields=fields(rows),
                by_stage={k:fields(v) for k,v in stages.items()})


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    group = cli.add_mutually_exclusive_group()
    group.add_argument('--verify',action='store_true')
    group.add_argument('--publish',action='store_true')
    args = cli.parse_args()
    path = HERE/'results.json'
    report = dict(protocol=PLAN,bits=list(BITS),sources=SOURCES)
    for split in ('dev','test'):
        key = 'evidence-paths-'+split+'-v1'
        if args.verify:
            digest = q.load(path)[split]['manifest']
            rows = rows_from(key[:-3],digest,COLUMNS)
        else:
            raw = q.load(STORE/(split+'.json'))
            rows = [dict(zip(COLUMNS,r,strict=True)) for r in raw]
        result = summarize(split,rows)
        if args.publish:
            digest = publish('toolVSS/'+key,COLUMNS,raw)
            assert rows_from(key[:-3],digest,COLUMNS)==rows
        if args.publish or args.verify:
            result['manifest'] = digest
        report[split] = result
        print(split,result['first'],result['coverage']['observed'],result['perfect_choices'],result['at_fixed_method'])
    if args.verify:
        assert report==q.load(path)
    else:
        (path if args.publish else STORE/'measured.json').write_text(json.dumps(report,indent=2)+'\n')
