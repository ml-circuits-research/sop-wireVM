"""Produce local smoke-test inputs and server-side reference traces from development only."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from evaluate import tests
from domains import category

stage = Path(sys.argv[1])
r = json.loads((stage/'receipt.json').read_text())
if r.get('recipe') in ('retained','steps','growth'):
    root=Path(os.environ['R'])/'world-context/runs'
    log=root/r['mode']/r['recipe']/'5/development.jsonl'
    assert r['mode'] in ('wireVSS','toolVSS') and r['epoch']==5
    run,=[x for x in json.loads((root/(r['recipe']+'.json')).read_bytes()) if x['model']==r['mode']]
    assert run['curve'][-1]['archive']==r['sha256']
    report=json.loads(log.with_suffix('.json').read_bytes())
    selected={k:[v['success'],v['total']] for k,v in report['groups'].items() if k in ('all','ordinary','draw','dialog')}
    selected['archive']=report['archive']
else:
    record = Path(__file__).parent/'results/round'/f"{r['name']}-{r['seed']}-selection.json"
    log = Path(os.environ['R'])/f"seed-{r['seed']}"/r['name']/str(r['epoch'])/'development.jsonl'
    selected=next(x for x in json.loads(record.read_text())['curve'] if x['epoch']==r['epoch'])
assert sha256(log.read_bytes()).hexdigest()==r['trace']
assert selected['archive']==r['sha256']
totals,hits=Counter(),Counter()
counts = Counter()
cases = []
n = 0
with log.open() as stream:
    for panel,groups in tests('typed','dev'):
        assert not panel
        for g in groups:
            expected = []
            for row in g:
                if row.get('example')=='context':
                    continue
                actual = json.loads(next(stream))
                assert row['split']=='dev'
                assert all(row.get(k)==actual[k] for k in ('source','session','turn','text'))
                part = 'supplement' if row.get('module') else category(row)[0]
                assert part==actual['domain']
                for k in (part,'all'):
                    totals[k]+=1
                    hits[k]+=int(actual['ok'])
                expected.append(actual)
                n += 1
            if len(g)!=len(expected):
                continue
            has = lambda name:any(c['type']==name for item in expected for c in item['calls'])
            kind = ('refusal' if any(item['error'] for item in expected) else
                    'lookup' if has('tool.knowledge-find') else
                    expected[0]['domain'] if len(expected)>1 else 'single')
            if kind=='single' or counts[kind]>=3:
                continue
            counts[kind]+=1
            cases.append(dict(kind=kind,world=None if g[0].get('module') else g[0]['initial_world'],
                inputs=[dict(text=x['text'],syntax=x['syntax']) for x in g],
                expected=[{k:x[k] for k in ('calls','response','error')} for x in expected]))
    assert next(stream,None) is None
assert n==r['development'][1]
for k in ('draw','dialog','all'):
    assert [hits[k],totals[k]]==selected[k]
assert hits['supplement']==selected['all'][0]-selected['ordinary'][0]
assert set(counts)=={'draw','dialog','supplement','lookup','refusal'} and min(counts.values())==3
print(json.dumps(cases))
