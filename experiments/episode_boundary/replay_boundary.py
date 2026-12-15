"""Independent sequential check. End a run before appending the next observation on mismatch."""
from copy import copy
from functools import partial
from multiprocessing import get_context
import json
import torch

import freeze_boundary as f
from boundary_rows import ARMS,HEADER,load,rows_from,HERE
from wirevm.tools.entry_evidence import GroundedPolicy


def walk(n):
    prefix = []
    live = set(ARMS)
    matched = dict.fromkeys(ARMS,0)
    for i in range(0,len(f.ds[n]),2):
        user = f.ds[n][i][0]
        prefix.append((user,f.syntax[user],None))
        choices = {}
        for name in sorted(live):
            p = policies[name].propose(prefix)
            choices[name] = (p.projection.contract.name,p.values) if p and p.complete else None
        text,record = f.ds[n][i+1]
        expected = record[:2] if record else None
        for name,choice in choices.items():
            assert bool(choice)==bool(rows[n,i][name+'_ready'])
            assert bool(choice and choice==expected)==bool(rows[n,i][name+'_exact'])
            if choice!=expected:
                live.remove(name)
            elif choice:
                matched[name] += 1
        if not live:
            break
        agreed = choices[min(live)]
        assert all(choices[a]==agreed for a in live)
        prefix.append((text,f.syntax[text],(*agreed,record[2]) if agreed else None))
    return [(a in live,matched[a]) for a in ARMS]


def check(split):
    global policies,rows
    result = load(HERE/'results.json')[split]
    data = rows_from('episode-boundary-'+split,result['manifest'],HEADER)
    rows = {(r['dialogue'],r['turn']):r for r in data}
    f.init(split)
    policies = {}
    for name,(destination,arguments) in f.SCOPES.items():
        view = copy(f.policy)
        view.global_projection = partial(f.policy.global_projection,recent_destination=destination,
                                         recent_binding=arguments)
        policies[name] = GroundedPolicy(view,f.evidence,filtered=True)
    with get_context('fork').Pool(12) as pool:
        outputs = pool.map(walk,f.ds,chunksize=8)
    counts = {key:[sum(r[j][i] for r in outputs) for j in range(len(ARMS))]
              for i,key in enumerate(('complete','replayed'))}
    for key,v in counts.items():
        assert v==result[key]['totals']
    return counts


if __name__=='__main__':
    torch.set_num_threads(1)
    data = dict(arms=ARMS)
    for split in ('dev','test'):
        data[split] = check(split)
        print(split,data[split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(data,indent=2)+'\n')
