"""Select intact development sessions by hash, without reading scores."""
from pathlib import Path
from sample import digest
import os,json
folder=Path(os.environ['R'])/'api/compact'
data=json.loads((folder/'groups.json').read_text())
assert digest(data)==json.loads((folder/'manifest.json').read_text())['sha256']
# The maximum is 18 * (12 calls plus stop) = 234 provider decisions.
# Sample multiple lengths and domains. Do not cut follow-up sessions.
counts=[('draw',1)]*5+[('dialog',4),('dialog',3),('implicit',3),('knowledge',1),('catalog',1),('dialog',1)]
chosen=[]
for domain,n in counts:
    pool=[g['uid'] for g in data if g['turns'][0]['domain']==domain and len(g['turns'])==n and g['uid'] not in chosen]
    if not pool:
        raise ValueError((domain,n,sorted({len(g['turns']) for g in data if g['turns'][0]['domain']==domain})))
    chosen.append(min(pool,key=lambda k:digest(['wire-only',k])))
selected=[g for g in data if g['uid'] in chosen]
assert sum(len(g['turns']) for g in selected)==18
spec=dict(parent=digest(data),ids=chosen,sha256=digest(selected),turns=18)
for dest in (folder/'short.json',Path(__file__).parent/'results/short.json'):
    if dest.exists():assert json.loads(dest.read_text())==spec
    else:dest.write_text(json.dumps(spec,indent=2)+'\n')
print(len(chosen),spec['sha256'])
