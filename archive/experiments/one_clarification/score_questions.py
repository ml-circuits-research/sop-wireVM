"""One decision to interrupt per path at most. A refused interruption costs a strict path."""
import argparse
import json
import numpy as np
from simulation import ARMS,HEAD,SPLITS,run,HERE,PREV,PLAN,source,load
from frame_score import rows_from
from score import stats
from experiments.e37_planning.export import publish


def score(rows,domains,split):
    def col(key):
        return np.array([[r[a+'_'+key] for a in ARMS] for r in rows])
    names = np.array([r['dialogue'] for r in rows])
    old = load(PREV/'results.json')[split]
    size,asked,answered = map(col,('size','offered','answered'))
    productive,strict,complete = map(col,('productive','strict','complete'))
    assert np.all(strict<=complete) and np.all(productive<=answered) and np.all(answered<=asked)
    assert np.all((size[:,1]>0)==asked[:,1]) and not asked[:,0].any()
    assert len(names)==len(set(names))
    wrong,tx = col('wrong'),col('wrong_transaction')
    if split=='soda':
        assert not answered.any() and np.all(wrong.sum(0)==old['proposals'][2])
        return dict(n=len(rows),offered=asked.sum(0).tolist(),wrong=wrong.sum(0).tolist())
    assert complete[:,0].sum()==old['complete']['totals'][2]
    assert col('matched')[:,0].sum()==old['replayed']['totals'][2]
    exposure = np.ones(len(names),bool)
    multi = np.array([r['calls']>1 for r in rows])
    unseen = np.array([r['unseen']==1 for r in rows])
    # A selector receives the same refusal indicator. On an answered offer exactly one
    # option can reproduce an exact logged call. All other branches stop immediately.
    blind = strict[:,1]/np.maximum(size[:,1],1)
    metrics = dict(strict=(exposure,strict),complete=(exposure,complete),multiple=(multi,strict),
                   unseen=(unseen,strict),wrong=(exposure,wrong),wrong_transaction=(exposure,tx))
    result = stats(names,{k:(m,z[:,:,None]) for k,(m,z) in metrics.items()},ARMS,((1,0),(2,0)))
    for k,(m,z) in metrics.items():
        d = result[k]
        d['totals'] = z[m].sum(0).tolist()
        d['gained'] = (z[m]>z[m,:1]).sum(0).tolist()
        d['lost'] = (z[m]<z[m,:1]).sum(0).tolist()
    blind_m = np.column_stack((blind,strict[:,1]))
    result['blind'] = stats(names,{k:(m,blind_m[:,:,None]) for k,m in
                           [('all',exposure),('several',size[:,1]>1),('single',size[:,1]==1)]},
                           ('uniform','choice'),((1,0),))
    for d in result['blind'].values():
        d['totals'] = [round(v[0],5) for v in d['totals']]
    result['counts'] = {k:col(k).sum(0).tolist() for k in
                        ('matched','offered','public','answered','earlier','productive','premature')}
    result['counts']['wrong_after_answer'] = (answered-productive).sum(0).tolist()
    result['counts']['declined'] = (asked-answered).sum(0).tolist()
    result['counts']['productive_without_prior_literal'] = (productive*(1-col('earlier'))).sum(0).tolist()
    by_domain = col('domain')
    result['revert'] = {}
    for j,arm in enumerate(ARMS[1:],1):
        result['revert'][arm] = {name:int(np.where(by_domain[:,j]==i,strict[:,0],strict[:,j]).sum())
                                 for i,name in enumerate(domains) if np.any(by_domain[:,j]==i)}
    return result


def accept(data):
    def survives(s):
        r = data[s]
        def delta(k):
            y = r[k]['totals']
            return y[1]-y[0]
        return (delta('strict')>0 and r['blind']['all']['choice-uniform'][0]>0
                and delta('wrong')<=0 and delta('wrong_transaction')<=0)
    return 'choice' if all(survives(s) for s in ('dev','test')) else 'silence'


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    cli.add_argument('--publish',action='store_true')
    args = cli.parse_args()
    assert not(args.verify and args.publish)
    path = HERE/'results.json'
    report = dict(arms=list(ARMS),protocol=PLAN)
    seen = set() if args.verify else {s['service_name'] for s in source('train')[0]}
    for split in SPLITS:
        tag = 'one-clarification-'+split
        if args.verify:
            prior = load(path)[split]
            digest,domains = prior['manifest'],prior['domains']
            rows = rows_from(tag,digest,HEAD)
        else:
            data,domains = run(split,seen)
            rows = [dict(zip(HEAD,r,strict=True)) for r in data]
        result = score(rows,domains,split)
        if args.publish:
            digest = publish('toolVSS/'+tag+'-v1',HEAD,data)
            assert rows_from(tag,digest,HEAD)==rows
        print(split,{k:v.get('totals',v) if isinstance(v,dict) else v for k,v in result.items() if k!='revert'},flush=True)
        if args.publish or args.verify:
            result.update(manifest=digest,domains=domains)
        report[split] = result
    report['decision'] = accept(report)
    if args.verify:
        assert load(path)==report
    if args.publish:
        path.write_text(json.dumps(report,indent=2)+'\n')
