"""Secondary replay under an explicit assumption about optional arguments."""
import argparse
import json
from multiprocessing import get_context
import numpy as np
import torch

import freeze_questions as model
from simulation import ARMS,HERE,source,respond,load,sha
from wirevm.tools.operation_clarification import gap,OneChoice
from score import stats
from frame_score import rows_from
from experiments.e37_planning.export import publish

METRICS = ('strict','complete','matched','wrong','wrong_transaction','crossed','asked')
HEADER = ('dialogue',)+tuple(a+'_'+k for a in ARMS for k in METRICS)


def same_effect(pred,actual):
    if pred==actual:
        return True
    if not pred or not actual or pred[0]!=actual[0]:
        return False
    defaults = declared[pred[0]]
    return (defaults|pred[1])==(defaults|actual[1])


def run(n):
    turns = model.ds[n]
    pending = OneChoice(model.offers)
    traces = {a:[] for a in ARMS}
    costs = {a:dict.fromkeys(METRICS,0) for a in ARMS}
    declined = set()
    for i in range(0,len(turns),2):
        text = turns[i][0]
        memo = []
        preds = {}
        for arm,history in traces.items():
            history.append((text,model.syntax[text],None))
            for prior,d in memo:
                if prior==history:
                    break
            else:
                d = model.policy.propose(history)
                memo.append((history,d))
            pred = (d.projection.contract.name,d.values) if d and d.complete else None
            gap_ = gap(d)
            if gap_ and arm!='silence' and not costs[arm]['asked']:
                menu = pending.ask(history,d) if arm=='choice' else None
                if menu or arm=='form':
                    costs[arm]['asked'] = 1
                    options = [v.value for v in menu[1].options] if menu else None
                    goal = next((r for _,r in turns[i+1::2] if r),None)
                    v = respond(goal,gap_.method[0],gap_.role,options)
                    if menu:
                        pred = pending.reply(history,menu[0],v)
                    elif v is not None:
                        pred = gap_.method,dict(gap_.assigned)|{gap_.role:v}
                    if not pred:
                        declined.add(arm)
            preds[arm] = pred
        answer,record = turns[i+1]
        expected = record[:2] if record else None
        for a,pred in preds.items():
            if not same_effect(pred,expected):
                if pred:
                    costs[a]['wrong'] = 1
                    costs[a]['wrong_transaction'] = int(model.methods[pred[0]].transactional)
                del traces[a]
                continue
            if pred:
                costs[a]['matched'] += 1
                if pred!=expected:
                    costs[a]['crossed'] = 1
            traces[a].append((answer,model.syntax[answer],(*pred,record[2]) if pred else None))
        if not traces:
            break
    for arm in traces:
        costs[arm]['complete'] = 1
        costs[arm]['strict'] = int(arm not in declined)
    return (n,)+tuple(costs[a][k] for a in ARMS for k in METRICS)


def simulate(split):
    global declared
    model.setup(split)
    declared = {(s['service_name'],c['name']):{k:v for k,v in c['optional_slots'].items() if v!='dontcare'}
                for s in source(split)[0] for c in s['intents']}
    with get_context('fork').Pool(12) as pool:
        return pool.map(run,model.ds,chunksize=10)


def scores(rows,split):
    from simulation import HEAD
    strict = load(HERE/'results.json')[split]
    parent = rows_from('one-clarification-'+split,strict['manifest'],HEAD)
    for r,p in zip(rows,parent,strict=True):
        assert r['dialogue']==p['dialogue']
        for arm in ARMS:
            if not r[arm+'_crossed']:
                for k in METRICS:
                    if k!='crossed':
                        assert r[arm+'_'+k]==p[arm+'_'+('offered' if k=='asked' else k)]
    values = {k:np.array([[r[a+'_'+k] for a in ARMS] for r in rows]) for k in METRICS}
    names = np.array([r['dialogue'] for r in rows])
    results = stats(names,{k:(names==names,x[:,:,None]) for k,x in values.items()},ARMS,((1,0),(2,0)))
    for k,v in values.items():
        results[k]['totals'] = v.sum(0).tolist()
    return results


if __name__=='__main__':
    torch.set_num_threads(1)
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    out = HERE/'defaults.json'
    report = dict(protocol=sha((HERE/'defaults.md').read_bytes()),arms=list(ARMS))
    for s in ('dev','test'):
        tag = 'clarification-defaults-'+s
        if verify:
            digest = load(out)[s]['manifest']
            rows = rows_from(tag,digest,HEADER)
        else:
            data = simulate(s)
            rows = [dict(zip(HEADER,v,strict=True)) for v in data]
        result = scores(rows,s)
        if not verify:
            digest = publish('toolVSS/'+tag+'-v1',HEADER,data)
            assert rows_from(tag,digest,HEADER)==rows
        print(s,{k:v['totals'] for k,v in result.items()},flush=True)
        result['manifest'] = digest
        report[s] = result
    if verify:
        assert load(out)==report
    else:
        out.write_text(json.dumps(report,indent=2)+'\n')
