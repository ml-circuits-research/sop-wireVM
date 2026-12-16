"""Grade the first divergence, charging reads separately from transactions."""
import argparse
import json
from itertools import groupby
from collections import Counter

from risk_replay import q, ARMS, HERE, OUT, PLAN, pack
from score_focus import summary
from hidden import HEAD, PARENT, rows_from, publish
import numpy as np

HEADER = ('dialogue','turn')+tuple(k+'_'+a for k in ('visible','move','hidden') for a in ARMS)


def ledger(split,ref,frozen):
    raw = (OUT/(split+'-risk.json')).read_bytes()
    assert q.sha(raw)==frozen['sha256']
    if split=='soda':
        schema,ds,_ = q.data(split)
    else:
        schema,ds = q.source(split)
        ds = dict(ds)
    assert q.sha(json.dumps(list(ds)).encode())==frozen['order']
    tx = {c.name:c.transactional for c in q.contracts(schema)}
    base = iter(ref)
    for i,((uid,turns),series) in enumerate(zip(ds.items(),json.loads(raw),strict=True)):
        name = str(i) if split=='soda' else uid
        assert len(turns)==2*len(series)
        for j,(visible,shadow) in enumerate(series):
            r = next(base)
            assert (name,2*j)==(r['dialogue'],r['turn'])
            target = turns[2*j+1][1]
            def code(action):
                if not action:
                    return 0
                method,values = tuple(action[0]),action[1]
                return 1+int(bool(target) and (method,values)==target[:2])+2*int(tx[method])
            shown = [code(a) for a,_ in visible]
            moves = [-1 if r['opening'] else k for _,k in visible]
            hidden = [-1]*len(ARMS) if shadow is None else [code(a) for a,_ in shadow]
            assert all(k<3 for k in shown[2:]+hidden[2:])
            yield name,2*j,*shown,*moves,*hidden
    assert next(base,None) is None


def paired_cost(deltas):
    # A path can move from an erroneous read to a success, worth two units.
    values, counts = np.unique(deltas,return_counts=True)
    n = len(deltas)
    draws = np.random.default_rng(731).multinomial(n,counts/n,size=10000) @ values
    low, high = np.percentile(draws,[2.5,97.5])
    return dict(paths=n, balance=sum(deltas), interval=[float(low),float(high)])


def breakdown(ref, rows, stats):
    counts = {a:Counter() for a in ARMS}
    scores = {a:[] for a in ARMS}
    traces = {a:dict() for a in ARMS}
    for uid,group in groupby(zip(ref,rows,strict=True),key=lambda pair:pair[0]['dialogue']):
        series = list(group)
        premature = successful = False
        for a in ARMS:
            outcome = 'complete'
            for r,s in series:
                v = s['hidden_'+a]
                assert v>=0
                if v in (1,3):
                    outcome = 'read' if v==1 else 'transaction'
                    counts[a][outcome+('_when_due' if r['target'] else '_when_idle')]+=1
                    break
                if r['target'] and not v:
                    outcome = 'omitted'
                    break
            if a=='combined':
                premature = outcome=='transaction' and not r['target']
                successful = outcome=='complete'
            if a in ('defer','priced'):
                if premature:
                    traces[a].setdefault('previously_premature', Counter())[outcome]+=1
                if successful:
                    traces[a].setdefault('previously_complete', Counter())[outcome]+=1
            counts[a][outcome]+=1
            scores[a].append(int(outcome=='complete')-int(outcome=='read'))
    result = {}
    for j,a in enumerate(ARMS):
        c = counts[a]
        assert c['complete']==stats['hidden']['totals'][j]
        assert c['transaction']==stats['hidden_tx']['totals'][j]
        assert c['read']+c['transaction']==stats['hidden_wrong']['totals'][j]
        c['gain']=c['complete']-counts['retained']['complete']
        c['extra_reads']=c['read']-counts['retained']['read']
        c['extra_wrong_transactions']=c['transaction']-counts['retained']['transaction']
        c['balance']=c['gain']-c['extra_reads']
        change = paired_cost([v-b for v,b in zip(scores[a],scores['retained'],strict=True)])
        assert change['balance']==c['balance']
        result[a] = dict(counts=dict(c),balance_change=change,trajectories=traces[a])
        if j>=2:
            assert sum(traces[a]['previously_premature'].values())==counts['combined']['transaction_when_idle']
            assert sum(traces[a]['previously_complete'].values())==counts['combined']['complete']
    return result


def evaluate(split,ref,rows):
    stats = summary(split,ref,rows,arms=ARMS)
    prior = q.load(HERE.parent/'observed_history/integration-results.json')[split]
    for k,stat in stats.items():
        assert stat['totals'][:2]==[prior[k]['totals'][j] for j in (0,3)],k
    if split!='soda':
        stats['costs']=breakdown(ref,rows,stats)
    return stats


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--verify',action='store_true')
    verify = p.parse_args().verify
    path = HERE/'risk-results.json'
    book = q.load(HERE/'risk-frozen.json')
    assert book['protocol']==PLAN and book['arms']==list(ARMS)
    result = dict(plan=PLAN,arms=ARMS,inputs=q.sha((HERE/'risk-frozen.json').read_bytes()))
    for split in pack.SPLITS:
        ref = rows_from('joint-transition-'+split,q.load(PARENT/'results.json')[split]['manifest'],HEAD)
        name = 'request-risk-'+split
        if verify:
            digest = q.load(path)[split]['manifest']
        else:
            raw = list(ledger(split,ref,book[split]))
            evaluate(split,ref,[dict(zip(HEADER,r,strict=True)) for r in raw])
            digest = publish('toolVSS/'+name+'-v1',HEADER,raw)
        rows = rows_from(name,digest,HEADER)
        stats = evaluate(split,ref,rows)
        result[split] = dict(stats,manifest=digest)
        print(split,{k:v['totals'] for k,v in stats.items() if 'totals' in v},flush=True)
    if verify:
        assert q.load(path)==json.loads(json.dumps(result))
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
