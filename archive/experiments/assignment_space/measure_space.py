"""Compare assignment decisions with fixed method, timing, exposure and proposal counts."""
import argparse
import json
import numpy as np

from collect import HERE,PLAN,STORE,PARENT,q
from freeze_space import PARENTS,DECODERS,SPLITS,jobs
from transition_scores import rows_from,HEAD as PRIOR,publish
from score import stats

HEAD = ('dialogue','turn','index','nodes','available','original','marginal','joint',
        'marginal_changed','joint_changed','disagree','edits_marginal','edits_joint')
PAIRS = ((1,0),(2,0),(2,1))


def observations(split):
    ref = q.load(HERE/'frozen.json')
    assert ref['prior']==q.sha((PARENT/'frozen.json').read_bytes())
    assert ref['protocol']==PLAN and ref['fit']==q.sha((HERE/'fit.json').read_bytes())
    blob = (STORE/(split+'.json')).read_bytes()
    assert q.sha(blob)==ref[split]['sha256']
    return json.loads(blob)


def ledger(split):
    turns = {} if split=='soda' else dict(q.source(split)[1])
    def edits(a,b):
        return sum(a.get(k)!=b.get(k) for k in a.keys()|b.keys())
    for j,((n,steps,chosen),(name,rows)) in enumerate(zip(jobs(split),observations(split),strict=True)):
        assert n==name
        uid = str(j) if split=='soda' else n
        for t,i,marginal,joint,nodes,roles in rows:
            assert i in chosen[t//2][:2]
            method,base,ready,_,_ = steps[t//2][2][i-2]
            assert ready
            target = None if split=='soda' else turns[n][t+1][1]
            reference = target[1] if target and tuple(method)==target[0] else None
            available = reference is not None and reference.keys()<=roles.keys() and all(
                reference.get(k) in values for k,values in roles.items())
            exact = [int(v==reference) for v in (base,marginal,joint)]
            assert not any(exact) or available
            yield (uid,t,i,nodes,int(available),*exact,int(marginal!=base),int(joint!=base),
                   int(marginal!=joint),edits(marginal,base),edits(joint,base))


def summary(split,decision,old,prior,lookup):
    j = PARENTS.index(decision)
    ids = np.array([r[decision+'_index'] for r in prior])
    active = ids>=2
    target = np.array([r['target'] for r in prior])
    exact = np.zeros((len(ids),3),bool)
    available = np.zeros(len(ids),bool)
    changes = np.zeros_like(exact)
    disagree = np.zeros_like(available)
    for k in np.flatnonzero(active):
        r = prior[k]
        data = lookup[r['dialogue'],r['turn'],ids[k]]
        exact[k] = [data[d] for d in DECODERS]
        available[k] = data['available']
        changes[k,1:] = data['marginal_changed'],data['joint_changed']
        disagree[k] = data['disagree']
    assert np.array_equal(exact[:,0],(ids==target)&active)
    assert not np.any((exact[:,1]!=exact[:,2]) & ~disagree)
    result = dict(proposals=int(active.sum()),available=int(available.sum()),changes=changes.sum(0).tolist(),
                  disagreements=int(disagree.sum()),wins=exact[disagree].sum(0).tolist())
    if split=='soda':
        assert old['proposals'][j]==active.sum() and not exact.any()
        return result
    def col(k):
        return np.array([r[k] for r in prior])
    names = col('dialogue')
    uid,ix = np.unique(names,return_inverse=True)
    def reduce(x):
        a = np.ones((len(uid),3),bool)
        np.logical_and.at(a,ix,x)
        return a
    def any_step(mask):
        return np.bincount(ix,weights=mask)>0
    required = target!=0
    tx = col(decision+'_transaction').astype(bool)
    wrong = active[:,None] & ~exact
    matched = exact | (~required & ~active)[:,None]
    live = np.ones((len(uid),3),bool)
    reached = np.empty_like(matched)
    for k,n in enumerate(ix):
        reached[k] = live[n]
        live[n] &= matched[k]
    assert np.array_equal(live,reduce(matched))
    movement,goal = col(decision+'_move'),col('goal')
    local = goal>=2
    seq = reduce(np.where(local[:,None],exact,(movement==goal)[:,None]))
    every = np.ones(len(uid),bool)
    all_turns = np.ones(len(ix),bool)
    ceiling = ~any_step((required & ~available) | (~required & active))
    assert np.all(live<=ceiling[:,None])
    result['ceiling'] = int(ceiling.sum())
    bound = q.load(HERE/'headroom.json')[split][decision]
    assert result['ceiling']==bound['maximum']
    assert available.sum()-exact[:,0].sum()==bound['counts']['recoverable_calls']
    paths = dict(complete=(every,live),entry=(every,reduce(matched | ~col('opening').astype(bool)[:,None])),
                 multiple=(np.bincount(ix,weights=required)>1,live),unseen=(any_step(col('new')),live),
                 sequence=(any_step(local),seq),first_wrong=(every,~reduce(~(reached & wrong))),
                 first_transaction=(every,~reduce(~(reached & wrong & tx[:,None]))))
    turns = dict(calls=(required,exact),wrong_all=(all_turns,wrong),
                 wrong_transaction=(all_turns,wrong & tx[:,None]),replayed=(required,reached & exact),
                 local_exact=(local,exact),local_wrong=(goal>=0,wrong & (movement>=2)[:,None]),
                 first_call=(col('first')==1,exact),switch=(goal==1,exact))
    for groups,metrics in [(uid,paths),(names,turns)]:
        result.update(stats(groups,{k:(mask,z[:,:,None]) for k,(mask,z) in metrics.items()},DECODERS,PAIRS))
        for k,(mask,z) in metrics.items():
            loc = result[k]
            loc.update(totals=z[mask].sum(0).tolist(),gained=(z[mask]&~z[mask,:1]).sum(0).tolist(),
                       lost=(~z[mask]&z[mask,:1]).sum(0).tolist())
            assert loc['totals'][0]==old[k]['totals'][j] and loc['n']==old[k]['n'],k
    result['paths_joint_won'] = int((live[:,2] & ~live[:,1]).sum())
    result['paths_marginal_won'] = int((live[:,1] & ~live[:,2]).sum())
    result['opening_domain'] = {s:live[any_step(col('domain')==k)].sum(0).tolist()
                                for k,s in enumerate(old['domains'])}
    return result


def selection(report):
    def gain(s,k,j):
        a = report[s]['scores'][k]['totals']
        return a[j]-a[0]
    joint = (report['test']['scores']['complete']['joint-marginal'][1]>0 and
             report['dev']['scores']['complete']['joint-marginal'][0]>0)
    keep = [name for j,name in enumerate(DECODERS) if j and all(gain(s,'complete',j)>0 and
            all(gain(s,k,j)<=0 for k in ('wrong_all','wrong_transaction','first_wrong','first_transaction'))
            for s in ('dev','test'))]
    chosen = ('joint' if joint and 'joint' in keep else keep[0] if keep else 'original')
    return dict(benefit_of_joint=joint,eligible=keep,retain=chosen)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    group = cli.add_mutually_exclusive_group()
    group.add_argument('--verify',action='store_true')
    group.add_argument('--publish',action='store_true')
    args = cli.parse_args()
    path = HERE/'results.json'
    report = dict(protocol=PLAN,arms=list(DECODERS),frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in SPLITS:
        tag = 'assignment-space-'+split
        old = q.load(PARENT/'results.json')[split]
        prior = rows_from('joint-transition-'+split,old['manifest'],PRIOR)
        if args.verify:
            digest = q.load(path)[split]['manifest']
            rows = rows_from(tag,digest,HEAD)
        else:
            raw = list(ledger(split))
            rows = [dict(zip(HEAD,r,strict=True)) for r in raw]
        lookup = {(r['dialogue'],r['turn'],r['index']):r for r in rows}
        assert len(rows)==len(lookup)
        assert set(lookup)=={(r['dialogue'],r['turn'],r[p+'_index']) for r in prior
                             for p in PARENTS if r[p+'_index']>=2}
        result = dict(prior=old['manifest'],nodes=sum(r['nodes'] for r in rows),
                      max_nodes=max(r['nodes'] for r in rows),distinct=len(rows))
        for parent in PARENTS:
            item = summary(split,parent,old,prior,lookup)
            result[parent] = item
            print(split,parent,{k:(v['totals'] if isinstance(v,dict) else v)
                                for k,v in item.items() if k!='opening_domain'},flush=True)
        if args.publish:
            digest = publish('toolVSS/'+tag+'-v1',HEAD,raw)
            assert rows_from(tag,digest,HEAD)==rows
        if args.publish or args.verify:
            result.update(manifest=digest)
        report[split] = result
    report.update(selection(report))
    print(report['retain'],report['eligible'],report['benefit_of_joint'])
    if args.publish:
        path.write_text(json.dumps(report,indent=2)+'\n')
    if args.verify:
        assert report==q.load(path)
