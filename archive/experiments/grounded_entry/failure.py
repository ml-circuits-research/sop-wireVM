"""Separate unsupported arguments from movement and default-only disagreements at entry."""
from collections import Counter
import json
import os
from pathlib import Path
from score_entry import HERE,OUT,load,sha,source,rows_from,HEAD
from wirevm.tools.discourse import contracts
from wirevm.tools.value_frames import kind

ENTRY = HERE.parent/'first_operation'
FIRST = Path(os.environ['B'])/'first-operation'


def failure():
    # The original GPU grids agree with portable decisions at every test turn.
    assert load(ENTRY/'replay.json')['test']['different']==0
    schema,ds = source('test')
    methods = {c.name:c for c in contracts(schema)}
    defaults = {(s['service_name'],m['name']):{k:v for k,v in m['optional_slots'].items() if v!='dontcare'}
                for s in schema for m in s['intents']}
    fields = {(s['service_name'],r['name']):r for s in schema for r in s['slots']}
    grids = (FIRST/'test-ground.json').read_bytes()
    assert sha(grids)==load(ENTRY/'frozen.json')['ground']['test']['sha256']
    choices = {(n,i):g for n,i,g in json.loads(grids)}
    indices = {k:str(j) for j,k in enumerate(sorted(methods))}
    raw = (OUT/'test.json').read_bytes()
    assert sha(raw)==load(HERE/'frozen.json')['test']['sha256']
    report = load(HERE/'results.json')['test']
    rows = rows_from('grounded-entry-test',report['manifest'],HEAD)
    premature = {k:{r['dialogue'] for r in rows if r['opening'] and not r['first'] and r[k+'_full']}
                 for k in ('previous','both','filtered')}
    data = {a:dict(cause=Counter(),unavailable=Counter(),roles=Counter()) for a in premature}
    for (n,turns),(name,steps) in zip(ds,json.loads(raw),strict=True):
        assert name==n
        t = next(i for i,z in enumerate(turns) if z[1])-1
        method,target,_ = turns[t+1][1]
        c = methods[method]
        row = steps[t//2]
        for a,prior in premature.items():
            case = data[a]
            if n in prior:
                reason = 'premature'
            elif 'method' not in row:
                reason = 'no_ready_method'
            elif tuple(row['method'])!=method:
                reason = 'different_method'
            else:
                grid = choices[n,t][indices[method]]
                assert row['base']==grid['values']
                extra = {} if a=='previous' else row['calendar']|row['names' if a=='both' else 'stable']
                selected = row['base']|{k:v[0] for k,v in extra.items()}
                absent = {k:v for k,v in target.items()
                          if v not in grid['available'][k] and selected.get(k)!=v}
                if selected==target:
                    reason = 'matched'
                elif set(c.required)<=selected.keys() and (defaults[method]|selected)==(defaults[method]|target):
                    reason = 'only_explicit_default'
                elif absent:
                    reason = 'unavailable'
                    groups = set()
                    for k,v in absent.items():
                        slot = fields[c.service,k]
                        groups.add('default' if defaults[method].get(k)==v else
                                   'boolean' if set(slot['possible_values'])=={'True','False'} else
                                   'category' if slot['is_categorical'] else kind(v))
                    case['unavailable']['+'.join(sorted(groups))]+=1
                    case['roles'].update(absent.keys())
                else:
                    reason = 'selection'
            case['cause'][reason]+=1
    for a,record in data.items():
        assert record['cause']['matched']==report['entry']['totals'][load(HERE/'results.json')['arms'].index(a)]
        record['roles'] = dict(record['roles'].most_common())
    return data


if __name__=='__main__':
    result = failure()
    for a,r in result.items():
        print(a,r['cause'],r['unavailable'],list(r['roles'].items())[:8])
    (HERE/'failure.json').write_text(json.dumps(result,indent=2)+'\n')
