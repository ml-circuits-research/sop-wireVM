"""Report verified, complete waves only. Exclude windows, markers and unfinished shards."""
from collections import Counter
from pathlib import Path
import json
root=Path(__file__).parent

def measure():
    audit=json.loads((root/'audit.json').read_text())
    train=json.loads((root/'train.json').read_text())
    old=json.loads((root.parent/'e11_scale/volume.json').read_text())['pure_10']
    totals=Counter({k:old[k] for k in ('items','wires','target_wires','circuits','target_circuits','positions')})
    report={}
    for wave,e in enumerate(train['episodes'],1):
        if wave<10:continue
        if wave>10:
            if not set(e['sources']).issubset(audit):break
            c=sum((Counter(audit[s]['training']) for s in e['sources']),Counter())
            assert e['items']==c['items'] and e['positions']==c['positions']
            totals.update({k:c[k] for k in totals})
        assert sum(s['positions'] for s in train['episodes'][:wave])==totals['positions']
        report[wave]=dict(totals,input_wires=totals['wires']-totals['target_wires'],
                          input_circuits=totals['circuits']-totals['target_circuits'])
    return report
if __name__=='__main__':print(json.dumps(measure(),indent=2))
