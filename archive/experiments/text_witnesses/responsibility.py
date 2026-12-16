"""Exploratory analysis after observing the main result. Hold both models fixed."""
from collections import Counter
import json
from pack_sources import source, load, HERE, OUT, PLAN, sha
from freeze_addresses import parent
from prefixes import SPLITS
from wirevm.tools.discourse import contracts


def report(split):
    schema,ds = source(split)
    ref = load(HERE/'frozen.json')['held'][split]
    raw = (OUT/(split+'-addresses.json')).read_bytes()
    assert sha(raw)==ref['sha256']
    ds = dict(ds)
    methods = {c.name:c for c in contracts(schema)}
    prior = parent(split)
    fields = dict(required=Counter(),optional=Counter())
    counts = {k: Counter() for k in ('parent','required_only','all')}
    for n,i,qs in json.loads(raw):
        p = prior[n,i]
        c = methods[tuple(p['method'])]
        values = p['values']
        target = ds[n][i+1][1]
        same = bool(target and target[0]==c.name)
        args = target[1] if same else {}
        additions = {}
        for k,ev in qs.items():
            if not ev or k in values:
                continue
            additions[k]=ev[-1]
            part = fields['required' if k in c.required else 'optional']
            if not same:
                part['other_method']+=1
            elif k not in args:
                part['not_requested']+=1
            elif ev[-1]!=args[k]:
                part['wrong_value']+=1
            else:
                part['right']+=1
        for mode, numbers in counts.items():
            add = {} if mode=='parent' else {k:v for k,v in additions.items() if mode=='all' or k in c.required}
            resolved = {**values,**add}
            if not all(k in resolved for k in p['holes']):
                continue
            if same and resolved==args:
                numbers['exact']+=1
            else:
                numbers['wrong']+=1
                numbers['wrong_transaction']+=int(c.transactional)
                numbers['no_call']+=int(not target)
    full = load(HERE/'results.json')['results'][split]
    for k in ('exact','wrong','wrong_transaction'):
        assert [counts[arm][k] for arm in ('parent','all')] == [full[k]['totals'][j][0] for j in (0,2)]
    return dict(fields=fields, proposals=counts)


if __name__=='__main__':
    results={s:report(s) for s in SPLITS[1:]}
    print(results)
    (HERE/'responsibility.json').write_text(json.dumps(dict(exploratory=True,protocol=PLAN,
        results=results),indent=2)+'\n')
