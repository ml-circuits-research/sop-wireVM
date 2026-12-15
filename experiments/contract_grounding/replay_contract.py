"""Replay policies on observations reached by their own proposals, to first disagreement."""
from multiprocessing import get_context
import json
import torch

import freeze_boundary as f
from count_relations import MODEL,HERE,sha
from residual import RESIDUAL
from score_contract import load_base,matrices,ARMS,rows_from,HEAD,load
from wirevm.tools.entry_evidence import GroundedPolicy
from wirevm.tools.contract_grounding import ContractGrounding,ContractPolicy,Votes


def run(n):
    prefix = []
    live = set(policies)
    matched = dict.fromkeys(live,0)
    for i in range(0,len(f.ds[n]),2):
        user = f.ds[n][i][0]
        prefix.append((user,f.syntax[user],None))
        chosen = {}
        for j in sorted(live):
            d = policies[j].propose(prefix)
            chosen[j] = (d.projection.contract.name,d.values) if d and d.complete else None
        reply,obs = f.ds[n][i+1]
        target = obs[:2] if obs else None
        for j,p in chosen.items():
            index = positions[n,i]
            assert bool(p)==ready[index,j] and bool(p and p==target)==exact[index,j]
            if p!=target:
                live.remove(j)
            elif p:
                matched[j] += 1
        if not live:
            break
        agreed = chosen[min(live)]
        assert all(chosen[j]==agreed for j in live)
        prefix.append((reply,f.syntax[reply],(*agreed,obs[2]) if agreed else None))
    return [(int(j in live),matched[j]) for j in policies]


def verify(split):
    global policies,positions,ready,exact
    report = load(HERE/'results.json')[split]
    rows = load_base(split)
    changes = rows_from('contract-grounding-'+split,report['manifest'],HEAD)
    ready,exact = matrices(rows,changes)
    positions = {(r['dialogue'],r['turn']):i for i,r in enumerate(rows)}
    f.init(split)
    schema = f.source(split)[0]
    base = GroundedPolicy(f.policy,f.evidence,filtered=True)
    policies = {0:base}
    for j,p in enumerate((MODEL,RESIDUAL),1):
        assert sha(p.read_bytes())==load(HERE/'frozen.json')['tables'][j-1]
        policies[j] = ContractPolicy(base,ContractGrounding(schema,Votes.load(p)))
    with get_context('fork').Pool(12) as pool:
        outcomes = pool.map(run,f.ds,chunksize=8)
    report_ = {key:[sum(r[j][i] for r in outcomes) for j in policies]
               for i,key in enumerate(('complete','replayed'))}
    assert all(v==report[k]['totals'][:3] for k,v in report_.items())
    return report_


if __name__=='__main__':
    torch.set_num_threads(1)
    result = dict(arms=list(ARMS[:3]))
    for s in ('dev','test'):
        result[s] = verify(s)
        print(s,result[s],flush=True)
    (HERE/'replay.json').write_text(json.dumps(result,indent=2)+'\n')
