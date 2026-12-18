"""Check every development session, including failures before the scored request."""
from collections import Counter
from metrics import ROOT, OUT, sha, read, save, MODES
import csv
import json
import sys
from statistics import median


def main(growth=False):
    inputs = [sha(ROOT/p) for p in ('dev.jsonl','multi-dev.json')]
    groups = read(ROOT/'multi-dev.json')
    assert len(groups)==53
    panels = {}
    attempts = {}
    for prefix, count in (('long',4),('remaining',1)):
        path = ROOT/(prefix+'-development.json')
        data = read(path)
        assert data['inputs']==inputs
        selected = {}
        for i,(g,e) in enumerate(zip(groups,data['episodes'],strict=True)):
            assert e['id']==g[0]['session']
            if e['ids']:
                assert e['depth']>100 and 34<=len(e['ids'])<=48
                selected[i]=len(e['ids'])+len(g)-1
        panels[prefix] = count,selected,sha(path)
        attempts[prefix] = dict(admitted=len(selected),rejected_pairings=data['skips'],digest=sha(path))
    assert Counter(i for _,s,_ in panels.values() for i in s)==Counter(range(len(groups)))
    with (OUT/'probes.csv').open() as f:
        archives = {(r['model'],r['arm']):r['archive'] for r in csv.DictReader(f)}
    if growth:
        assert read(OUT/'long-inputs.json')==dict(inputs=inputs,panels=attempts)
        for model in MODES:
            path=ROOT/'runs'/model/'growth/5'
            digest=sha(path/'model.zip')
            assert digest==read(path/'training.json')['archive']==read(path/'development.json')['archive']
            archives[model,'growth']=digest
    scores,details = [],[]
    for model in MODES:
        for arm in (('steps','growth') if growth else ('released','steps')):
            rows = {}
            for prefix,(count,selected,stamp) in panels.items():
                for k in range(count):
                    record=read(ROOT/f'{prefix}-{model}-{arm}-{k}.json')
                    assert record['inputs']==inputs and record['bank']==stamp
                    assert record['archive']==archives[model,arm]
                    assert (record['mode'],record['arm'],record['size'],record['shard'])==(model,arm,count,k)
                    for row in record['rows']:
                        i=row['i']
                        assert i%count==k and i not in rows and selected[i]==row['prior']
                        assert row['category']==groups[i][-1]['category']
                        assert row['own']==(row['global'] and row['visible'])
                        assert row['complete']==(row['first']==-1 and row['own'])
                        assert 0<=row['clock']<=row['prior'] and row['correct']<=row['prior']
                        rows[i]=row
            assert set(rows)==set(range(53))
            for i in sorted(rows):
                details.append(dict(model=model,arm=arm,session=groups[i][0]['session'],**rows[i]))
            for category in ['all',*sorted({r['category'] for r in rows.values()})]:
                subset = [r for r in rows.values() if category=='all' or r['category']==category]
                def total(k):
                    return sum(int(r[k]) for r in subset)
                scores.append(dict(model=model,arm=arm,category=category,sessions=len(subset),
                    prior=total('prior'),correct=total('correct'),refused=total('refused'),
                    first_failed=sum(r['first']==0 for r in subset),
                    median_wires=median(r['depth'] for r in subset),
                    long_before_last=sum(r['clock']>=10 and r['depth']>100 for r in subset),
                    visible=total('visible'),effect=total('global'),own=total('own'),
                    complete=total('complete'),restored=total('restored'),archive=archives[model,arm]))
            print(next(r for r in scores if r['model']==model and r['arm']==arm))
    if growth:
        save('long-growth-development.csv',scores)
        save('long-growth-requests.csv',details)
        return
    save('long-development.csv',scores)
    save('long-requests.csv',details)
    (OUT/'long-inputs.json').write_text(json.dumps(dict(inputs=inputs,panels=attempts),indent=2)+'\n')


if __name__=='__main__':
    main('--growth' in sys.argv)
