"""Which earlier failure prevents a repaired local decision from being reached?"""
from collections import Counter
import json
from pathlib import Path
import os
from path import HEADER as PATH
from scorecard import HEAD,HERE,load,rows_from,source,verified
from wirevm.tools.open_catalog import Catalog
from wirevm.tools.value_frames import kind

ENTRY = HERE.parent/'first_operation'
ARCHIVE = Path(os.environ['B'])/'first-operation'


def opening():
    # The portable and batched destination estimators have identical test decisions.
    assert load(ENTRY/'replay.json')['test']['different']==0
    schema,ds = source('test')
    catalog = Catalog(schema)
    fields = {(s['service_name'],f['name']):f for s in schema for f in s['slots']}
    defaults = {(s['service_name'],m['name']):m['optional_slots'] for s in schema for m in s['intents']}
    path = load(HERE/'path.json')['test']
    previous = load(HERE/'results.json')['test']
    closed = rows_from('operation-path-test',path['manifest'],PATH)
    outcomes = {r['dialogue']:r for r in closed}
    local = rows_from('argument-sources-test',previous['manifest'],HEAD)
    blocked = Counter(r['dialogue'] for r in local if r['exact'] and not r['base_exact']
                      and outcomes[r['dialogue']]['joint_replayed']==0)
    config = load(ENTRY/'frozen.json')
    moves = iter(verified(ARCHIVE/'test-moves.json',dict(sha256=config['moves']['test'])))
    choices = verified(ARCHIVE/'test-ground.json',config['ground']['test'])
    grid = {(n,i):g for n,i,g in choices}
    groups = {}
    for n,turns in ds:
        ranking = [next(moves)[1] for _ in range(0,len(turns),2)]
        first = next(i for i in range(1,len(turns),2) if turns[i][1])
        method,args,_ = turns[first][1]
        j,ready = ranking[first//2]
        end = outcomes[n]
        missing = {}
        mechanisms = set()
        if end['joint_through']<first//2:
            label = 'premature'
        elif j!=catalog.indices[method]:
            label = 'method'
        elif not ready:
            label = 'timing'
        else:
            selected = grid[n,first-1][str(j)]
            for k,v in args.items():
                if v not in selected['available'][k]:
                    slot = fields[method[0],k]
                    missing[k] = 'categorical' if slot['is_categorical'] else kind(v)
                    mechanisms.add('default' if v!='dontcare' and defaults[method].get(k)==v else
                                   'boolean' if set(slot['possible_values'])=={'True','False'} else missing[k])
            label = 'evidence' if missing else 'choice' if selected['values']!=args else 'reached'
        assert (label=='reached')==bool(end['joint_replayed'])
        for group,count in [('all',1),('blocked_gains',blocked[n])]:
            if not count:
                continue
            stats = groups.setdefault(group,dict(cause=Counter(),missing_types=Counter(),missing_fields=Counter(),mechanisms=Counter()))
            stats['cause'][label]+=count
            if missing:
                stats['missing_types']['+'.join(sorted(set(missing.values())))]+=count
                stats['mechanisms']['+'.join(sorted(mechanisms))]+=count
                for k in missing:
                    stats['missing_fields'][k]+=count
    assert next(moves,None) is None
    assert sum(groups['blocked_gains']['cause'].values())==load(HERE/'reach.json')['test']['blocked_before_or_at_first_call']
    for data in groups.values():
        data['missing_fields'] = dict(data['missing_fields'].most_common())
    return groups


if __name__=='__main__':
    report = opening()
    (HERE/'opening.json').write_text(json.dumps(report,indent=2)+'\n')
    for k,data in report.items():
        print(k,data['cause'],data['missing_types'],list(data['missing_fields'].items())[:12])
