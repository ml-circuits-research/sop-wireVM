"""Sample whole development groups for comparison with an isolated browser."""
import json,os,sys
from pathlib import Path
from collections import Counter
from metrics import read,sha
from evaluate import tests

r=read(Path(sys.argv[1])/'receipt.json')
folder=Path(os.environ['R'])/'role-observations/twice-731'/('roles-twice-'+r['mode'])/str(r['epoch'])
report=read(folder/'development.json')
trace=folder/'development.jsonl'
assert r['sha256']==report['archive']==sha(folder/'model.zip')
assert r['trace']==report['trace']==sha(trace)
samples=[]
counts=Counter()
hits=total=0
with trace.open() as f:
    for panel,batch in tests('typed','dev'):
        assert not panel
        for group in batch:
            verdicts=[]
            for x in group:
                if x.get('example')=='context':continue
                t=json.loads(next(f))
                assert x['split']=='dev' and all(t[k]==x.get(k) for k in ('source','session','turn'))
                verdicts.append(t['ok'])
                total+=1
                hits+=t['ok']
            if not verdicts or len(verdicts)!=len(group):continue
            kind=t['domain']
            if any('tool.dialog-relate' in x['calls'] for x in group):kind='roles'
            if any('tool.knowledge-find' in x['calls'] for x in group):kind='lookup'
            if counts[kind]>=3:continue
            samples.append(dict(kind=kind,group=group,ok=verdicts))
            counts[kind]+=1
    assert next(f,None) is None
assert [hits,total]==r['development'] and counts['roles']==counts['draw']==counts['lookup']==3
print(json.dumps(samples))
