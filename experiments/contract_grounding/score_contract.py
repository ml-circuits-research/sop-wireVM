"""Join only proposed additions to the log. Reuse the earlier ledger for all other decisions."""
import argparse
from collections import Counter,defaultdict
import json
import numpy as np

from freeze_contract import (raw,previous,load,sha,contracts,source,HERE,ENTRY,DATA,PLAN,DESIGN,
                             ARMS,SPLITS)
from score_entry import rows_from,HEAD as PRIOR
from experiments.e37_planning.export import publish
from score import stats

HEAD = ('dialogue','turn','arm','role','novel','signal','outcome','ready','exact')
SIGNALS = ('quantity','boolean','named')
OUTCOMES = ('no_call','different_method','omitted','wrong_value','right')
PAIRS = ((1,0),(2,0),(1,3),(2,4),(2,1))


def additions(split):
    frozen = load(HERE/'frozen.json')
    blob = (DATA/(split+'.json')).read_bytes()
    assert frozen[split]['sha256']==sha(blob) and frozen['arms']==list(ARMS)
    assert frozen['protocol']==PLAN and frozen['additional']==DESIGN
    assert frozen['previous']==sha((ENTRY/'frozen.json').read_bytes())
    schema,ds = source('test' if split=='soda' else split)
    turns = dict(ds)
    methods = {c.name:c for c in contracts(schema)}
    known = set(load(HERE/'counts.json')['roles'])
    labels = sorted({(c.service,k) for c in methods.values() for k in c.required+c.optional})
    for ordinal,((n,steps),(uid,updates)) in enumerate(zip(raw(split),json.loads(blob),strict=True)):
        assert n==uid
        for i,choices in updates:
            step = steps[i//2]
            assert step['move'] in (-1,1)
            method,selected = previous(step)
            c = methods[tuple(method)]
            target = turns[n][i+1][1] if split!='soda' else None
            for a,extra in enumerate(choices,1):
                assert not extra.keys() & selected.keys()
                values = selected | {k:v['evidence']['value'] for k,v in extra.items()}
                assert values.keys()<=set(c.required+c.optional)
                ready = set(c.required)<=values.keys()
                exact = bool(ready and target and target[:2]==(c.name,values))
                for k,v in sorted(extra.items()):
                    code = (0 if not target else 1 if c.name!=target[0] else 2 if k not in target[1]
                            else 3 if target[1][k]!=values[k] else 4)
                    signal = SIGNALS.index(v['evidence']['relation'].split('/')[0])
                    key = n if split!='soda' else str(ordinal)
                    yield key,i,a,labels.index((c.service,k)),int(k not in known),signal,code,int(ready),int(exact)


def load_base(split):
    report = load(ENTRY/'results.json')[split]
    return rows_from('grounded-entry-'+split,report['manifest'],PRIOR)


def matrices(rows,changes):
    pos = {(r['dialogue'],r['turn']):i for i,r in enumerate(rows)}
    assert len(pos)==len(rows)
    def col(k):
        return np.repeat(np.array([r['filtered_'+k] for r in rows],bool)[:,None],len(ARMS),1)
    ready,exact = col('full'),col('exact')
    active = set()
    for change in changes:
        j = pos[change['dialogue'],change['turn']]
        a = change['arm']
        assert 0<a<len(ARMS) and rows[j]['move'] in (-1,1)
        if (j,a) in active:
            assert (ready[j,a],exact[j,a])==(change['ready'],change['exact'])
        active.add((j,a))
        ready[j,a],exact[j,a] = change['ready'],change['exact']
    assert np.all(~ready[:,:1]|ready) and np.all(~exact|ready)
    return ready,exact


def assignments(changes):
    report = {}
    for j,a in enumerate(ARMS[1:],1):
        subset = [r for r in changes if r['arm']==j]
        def tally(rows):
            counts = Counter(OUTCOMES[r['outcome']] for r in rows)
            return dict(n=len(rows),**counts)
        report[a] = dict(total=tally(subset),novel=tally([r for r in subset if r['novel']]),
                         **{k:tally([r for r in subset if r['signal']==s]) for s,k in enumerate(SIGNALS)})
    return report


def measure(split,changes):
    prior = load(ENTRY/'results.json')[split]
    rows = load_base(split)
    ready,exact = matrices(rows,changes)
    x = {k:np.array([r[k] for r in rows]) for k in ('dialogue','turn','goal','call','move','transaction','first')}
    tx = x['transaction'][:,None].astype(bool)
    result = dict(additions=assignments(changes))
    if split=='soda':
        assert not exact.any() and ready[:,0].sum()==prior['proposals'][4]
        return dict(result,n=len(rows),proposals=ready.sum(0).tolist(),transactional=(ready&tx).sum(0).tolist())
    call = x['call'].astype(bool)
    local = x['goal']>=2
    bad = ready & ~exact
    right = np.where(call[:,None],exact,~ready)
    names = x['dialogue']
    uid,ix = np.unique(names,return_inverse=True)
    def reduce(decisions):
        passing = np.ones((len(uid),len(ARMS)),bool)
        np.logical_and.at(passing,ix,decisions)
        return passing
    reached = np.empty_like(right)
    live = np.ones((len(uid),len(ARMS)),bool)
    for i,j in enumerate(ix):
        assert x['turn'][i]==(x['turn'][i-1]+2 if i and ix[i-1]==j else 0)
        reached[i] = live[j] & exact[i]
        live[j] &= right[i]
    assert np.array_equal(live,reduce(right))
    seq = reduce(np.where(local[:,None],exact,(x['goal']==x['move'])[:,None]))
    first = reduce(~x['first'][:,None].astype(bool)|reached)
    paths = dict(complete=(uid==uid,live),entry=(uid==uid,first),
                 multiple=(np.bincount(ix,weights=call)>1,live),
                 sequence=(np.bincount(ix,weights=local)>0,seq))
    every = x['turn']>=0
    turns = dict(switch=(x['goal']==1,exact),local_exact=(local,exact),
                 local_wrong=(x['goal']>=0,bad & (x['move']>=2)[:,None]),replayed=(call,reached),
                 wrong_all=(every,bad),wrong_transaction=(every,bad & tx),extra=(~call,ready),
                 calls=(call,exact))
    for groups,metrics in [(uid,paths),(names,turns)]:
        result.update(stats(groups,{k:(m,z[:,:,None]) for k,(m,z) in metrics.items()},ARMS,PAIRS))
        for k,(m,z) in metrics.items():
            d = result[k]
            d['totals'] = [v[0] for v in d['totals']]
            d['gained'] = (z[m]&~z[m,:1]).sum(0).tolist()
            d['lost'] = (z[m,:1]&~z[m]).sum(0).tolist()
            if k in prior:
                assert d['n']==prior[k]['n'] and d['totals'][0]==prior[k]['totals'][4]
    return result


def decide(report):
    def delta(split,key,i):
        v = report[split][key]['totals']
        return v[i]-v[0]
    eligible = [i for i in (1,2) if all(delta(s,'complete',i)>0 and delta(s,'wrong_all',i)<=0 and
                delta(s,'wrong_transaction',i)<=0 for s in ('dev','test'))]
    sizes = [0]+[load(HERE/(name+'.json'))['bytes'] for name in ('counts','residual')]
    chosen = min(eligible,key=lambda i:(delta('dev','wrong_all',i),sizes[i]),default=0)
    return ARMS[chosen]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    verify = parser.parse_args().verify
    out = HERE/'results.json'
    report = dict(arms=list(ARMS),protocol=PLAN,additional=DESIGN)
    for split in SPLITS:
        tag = 'contract-grounding-'+split
        if verify:
            digest = load(out)[split]['manifest']
            changes = rows_from(tag,digest,HEAD)
        else:
            data = list(additions(split))
            changes = [dict(zip(HEAD,row,strict=True)) for row in data]
        record = measure(split,changes)
        if not verify:
            digest = publish('toolVSS/'+tag+'-v1',HEAD,data)
            assert changes==rows_from(tag,digest,HEAD)
        record['manifest'] = digest
        report[split] = record
        print(split,{k:v['totals'] if isinstance(v,dict) else v for k,v in record.items() if k!='additions'},flush=True)
    report['decision'] = decide(report)
    print('Retain',report['decision'])
    if verify:
        assert report==load(out)
    else:
        out.write_text(json.dumps(report,indent=2)+'\n')
