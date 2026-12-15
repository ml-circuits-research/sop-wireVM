"""Conditional performance, strict paths from entry, and post-hoc limits on scope changes."""
import argparse
import json
import numpy as np
from boundary_rows import ARMS,HERE,PREV,DESIGN,HEADER,CAUSE,ledger,load,rows_from
from score import stats
from experiments.e37_planning.export import publish

PAIRS = ((1,0),(2,0),(3,0),(1,2))


def measure(rows,split):
    x = {k:np.array([r[k] for r in rows]) for k in HEADER}
    def column(key):
        return np.column_stack([x[a+'_'+key] for a in ARMS]).astype(bool)
    users = x['dialogue']
    uid,idx = np.unique(users,return_inverse=True)
    def across(values):
        out = np.ones((len(uid),values.shape[1]),bool)
        np.logical_and.at(out,idx,values)
        return out
    def count(condition):
        return np.bincount(idx,weights=condition)
    def ceiling(possible):
        return int(across(possible[:,None]).sum())

    call = x['call'].astype(bool)
    local = x['goal']>=2
    switch = x['goal']==1
    active = x['goal']>=0
    old = x['old_value']==1
    repeat = x['repeated']==1
    single = x['turn']>=0
    ready,exact,right = map(column,('ready','exact','right'))
    wrong = ready & ~exact
    good = np.where(call[:,None],exact,~ready)
    assert np.all(good[x['move']!=1]==good[x['move']!=1,:1])
    assert np.all(right[:,0]==right[:,3]) and np.all(right[:,1]==right[:,2])
    assert (count(x['first'])==1).all()
    path = across(good)
    alive = np.ones_like(path)
    visited = np.empty_like(good)
    for i,j in enumerate(idx):
        assert x['turn'][i]==(x['turn'][i-1]+2 if i and idx[i-1]==j else 0)
        visited[i] = alive[j]
        alive[j] &= good[i]
    assert np.array_equal(path,alive)
    reached = visited & exact
    fail = visited & ~good
    assert np.array_equal(fail.sum(0)+path.sum(0),np.full(len(ARMS),len(uid)))
    sequence = across(np.where(local[:,None],exact,(x['goal']==x['move'])[:,None]))
    entry = across(~x['first'][:,None].astype(bool)|reached)
    prior = load(PREV/'results.json')[split]
    baseline = load(PREV/'results.json')['arms'].index('filtered')
    complete = dict(complete=(uid==uid,path),multiple=(count(call)>1,path),
                    sequence=(count(local)>0,sequence),entry=(uid==uid,entry),
                    changing_service=(count(switch)>0,path))
    measures = dict(local_exact=(local,exact),local_wrong=(active,wrong & (x['move']>=2)[:,None]),
                    wrong_all=(single,wrong),wrong_transaction=(single,wrong & column('transaction')),
                    extra=(~call,ready),calls=(call,exact),replayed=(call,reached),
                    switch=(switch,exact),destination=(switch,right),
                    switch_old=(switch & old,exact),switch_other=(switch & ~old,exact),
                    repeated=(switch & repeat,exact),failure_switch=(switch,fail),
                    failure_entry=(~active,fail),failure_local=(local,fail),
                    failure_extra=(active & ~call,fail))
    result = {}
    for ids,metrics in ((uid,complete),(users,measures)):
        result.update(stats(ids,{k:(m,z[:,:,None]) for k,(m,z) in metrics.items()},ARMS,PAIRS))
        for k,(mask,z) in metrics.items():
            d = result[k]
            d['totals'] = [v[0] for v in d['totals']]
            d['gained'] = (z[mask]&~z[mask,:1]).sum(0).tolist()
            d['lost'] = (~z[mask]&z[mask,:1]).sum(0).tolist()
            if k in prior:
                assert d['n']==prior[k]['n'] and d['totals'][0]==prior[k]['totals'][baseline],k
    for k in ('entry','sequence','local_exact','local_wrong'):
        assert len(set(result[k]['totals']))==1
    result['oracle_paths'] = dict(
        choose_scope_each_turn=ceiling(good.any(axis=1)),
        repair_all_missed_switches=ceiling(good[:,0]|switch),
        repair_all_switches_and_spurious_departures=ceiling(good[:,0]|switch|((x['move']==1)&~call)),
        repair_opening=ceiling(good[:,0]|~active),
        repair_local_calls=ceiling(good[:,0]|local))
    result['baseline_errors'] = {k:{label:int(((x['obstacle']==i)&use).sum())
                                    for i,label in enumerate(CAUSE) if i}
                                 for k,use in [('all_calls',call),('switches',switch),
                                               ('first_missed_switch',switch&fail[:,0])]}
    return result


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    opts = cli.add_mutually_exclusive_group(required=True)
    opts.add_argument('--verify',action='store_true')
    opts.add_argument('--publish',action='store_true')
    opts.add_argument('--preview',action='store_true')
    args = cli.parse_args()
    output = HERE/'results.json'
    report = dict(protocol=DESIGN,arms=ARMS)
    for split in ('dev','test'):
        tag = 'episode-boundary-'+split
        if args.verify:
            digest = load(output)[split]['manifest']
            rows = rows_from(tag,digest,HEADER)
        else:
            rows = ledger(split)
        result = measure(rows,split)
        print(split,{k:v.get('totals',v) for k,v in result.items() if k!='baseline_errors'},flush=True)
        if args.publish:
            digest = publish('toolVSS/'+tag+'-v1',HEADER,[tuple(r[k] for k in HEADER) for r in rows])
            assert rows_from(tag,digest,HEADER)==rows
        if not args.preview:
            result['manifest'] = digest
        report[split] = result
    if args.verify:
        assert load(output)==json.loads(json.dumps(report))
    elif args.publish:
        output.write_text(json.dumps(report,indent=2)+'\n')
