"""Summarize the complete crossed capability panel, preserving failed attempts."""
import csv
import json
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parent/'results'
rows = json.loads((root/'terra.json').read_text())['results']
reference = json.loads((root/'plans.json').read_text())
assert {k:len({r['name'] for r in rows if r['area']==k}) for k in ('drawing','questions')} == dict(drawing=20,questions=11)
assert Counter((r['name'],r['menu']) for r in rows)==Counter((name,m) for name in {r['name'] for r in rows} for m in (66,95))
with (root/'matrix.csv').open('w') as out:
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['case','area','menu','turns','turns_ok','all_ok','calls','refusals','provider_requests','usage_usd','reference_calls','reference_fits'])
    for r in rows:
        turns=r['steps']
        assert r['ok']==all(t['ok'] for t in turns)
        plan=next((p for p in reference if f"{p['intent']}-{p['n']}"==r['name'] and p['menu']==r['menu']),{})
        w.writerow([r['name'],r['area'],r['menu'],len(turns),sum(t['ok'] for t in turns),r['ok'],
                    sum(len(t['actions']) for t in turns),sum(len(t['refused']) for t in turns),
                    sum(t['usage']['requests'] for t in turns),round(sum(t['usage']['usd'] for t in turns),6),
                    plan.get('calls',''),plan.get('ok','')])
