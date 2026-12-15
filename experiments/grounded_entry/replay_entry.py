"""Replay from initial turns. Neither proposal receives an observation after disagreement."""
from datetime import date
from multiprocessing import get_context
import json
import torch

from freeze_entry import HERE,OUT,load,sha,PLAN,MODEL,WEIGHTS,source,read,BASE,networks
from wirevm.tools.entry_evidence import EntryEvidence,GroundedPolicy
from wirevm.tools.catalog_model import CatalogModel
from wirevm.tools.operation_path import PathPolicy
from wirevm.tools.projected_turn import Interpreter
from wirevm.tools.argument_sources import Dialogue


def rollout(n):
    turns = ds[n]
    history = []
    live = {'both','filtered'}
    matched = dict.fromkeys(live,0)
    for i in range(0,len(turns),2):
        user = turns[i][0]
        history.append((user,syntax[user],None))
        predictions = {}
        for name in sorted(live):
            p = policies[name].propose(history)
            pred = (p.projection.contract.name,p.values) if p and p.complete else None
            predictions[name] = pred
        # Only now may the environment compare the action and consider returning rows.
        text,record = turns[i+1]
        expected = record[:2] if record else None
        for name,pred in predictions.items():
            outcome = (int(bool(pred)),int(bool(pred) and pred==expected))
            assert outcome==decision[n,i,name]
            if pred!=expected:
                live.remove(name)
            elif pred:
                matched[name] += 1
        if not live:
            break
        chosen = predictions[min(live)]
        assert all(predictions[k]==chosen for k in live)
        history.append((text,syntax[text],(*chosen,record[2]) if chosen else None))
    return {k:(int(k in live),matched[k]) for k in policies}


def run(split):
    global ds,syntax,policies,decision
    from score_entry import rows_from,HEAD,ARMS
    report = load(HERE/'results.json')[split]
    rows = rows_from('grounded-entry-'+split,report['manifest'],HEAD)
    arms = ('both','filtered')
    decision = {(r['dialogue'],r['turn'],a):(r[a+'_full'],r[a+'_exact']) for r in rows for a in arms}
    schema,series = source(split)
    ds = dict(series)
    syntax,inputs = read(series)
    assert inputs==load(HERE.parent/'first_operation'/(split+'.json'))['readings']
    table = load(HERE/'table.json')
    assert table['protocol']==PLAN and sha(MODEL.read_bytes())==table['sha256']
    assert sha(WEIGHTS.read_bytes())==load(HERE/'frozen.json')['weights']
    origin = date.fromisoformat(table['origin'])
    machine = Interpreter(schema,BASE,*networks(),year=origin.year)
    evidence = EntryEvidence(schema,machine.codec,MODEL,origin=origin)
    policy = PathPolicy(schema,CatalogModel.load(WEIGHTS),Dialogue(machine,schema))
    policies = {k:GroundedPolicy(policy,evidence,filtered=k=='filtered') for k in arms}
    with get_context('fork').Pool(12) as pool:
        answers = pool.map(rollout,ds,chunksize=10)
    check = {}
    for name in arms:
        check[name] = {metric:sum(row[name][i] for row in answers)
                       for i,metric in enumerate(('complete','replayed'))}
        for k,n in check[name].items():
            assert n==report[k]['totals'][ARMS.index(name)]
    return check


if __name__=='__main__':
    torch.set_num_threads(1)
    result = {}
    for s in ('dev','test'):
        result[s] = run(s)
        print(s,result[s],flush=True)
    (HERE/'replay.json').write_text(json.dumps(result,indent=2)+'\n')
