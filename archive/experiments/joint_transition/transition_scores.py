"""Reconstruct held choices from the frozen indices, then score agreement with the log."""
import argparse
import json
import numpy as np
from learn_transition import ARMS,HERE,STORE,PLAN,q,arrays
from pack_transitions import SPLITS,label
from score_contract import load_base
from frame_score import rows_from
from score import stats
from experiments.e37_planning.export import publish

HEAD = ('dialogue','turn','opening','first','domain','new','goal','target','count','ready','nominated',
        'local_move')+tuple(arm+'_'+k for arm in ARMS for k in ('index','move','transaction','method'))
PAIRS = ((1,0),(2,0),(2,1))


def sealed(split):
    frozen = q.load(HERE/'frozen.json')
    assert frozen['protocol']==PLAN and frozen['arms']==list(ARMS)
    assert frozen['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert frozen[split]['parent']==q.sha((HERE/(split+'.json')).read_bytes())
    choices = (STORE/(split+'-choices.json')).read_bytes()
    assert q.sha(choices)==frozen[split]['sha256']
    _,observations = arrays(split)
    return observations,json.loads(choices)


def manifest(split):
    schema,series = q.source('test' if split=='soda' else split)
    domains = sorted({s['service_name'].rsplit('_',1)[0] for s in schema})
    ds = dict(series)
    raw,ids = sealed(split)
    old = iter(load_base(split))
    rows = []
    splits = {s['service_name'] for s in q.source('train')[0]}
    for ordinal,((uid,steps),(n,reference)) in enumerate(zip(raw,q.nominations(split),strict=True)):
        assert uid==n and len(steps)==len(reference)
        turns = ds[uid] if split!='soda' else [('',None),(None,None)]
        identity = uid if split!='soda' else str(ordinal)
        first = next((r[0][0] for _,r in turns if r),None)
        domain = domains.index(first.rsplit('_',1)[0]) if first else -1
        new = int(first is not None and first not in splits)
        for j,((move,serial,proposals),original) in enumerate(zip(steps,reference,strict=True)):
            parent = next(old)
            assert (parent['dialogue'],parent['turn'],parent['move'])==(identity,2*j,move)
            obs = turns[2*j+1][1]
            assert bool(obs)==parent['call']
            target = label(proposals,obs)
            methods = [tuple(r[0]) for r in proposals]
            assert len(set(methods))==len(methods)
            choices = ids[len(rows)]
            assert serial==choices[0]
            # The original decision might name an incomplete action, which never executes.
            if original:
                k = methods.index(original[0])
                assert proposals[k][1]==original[1]
                assert serial==(k+2 if proposals[k][2] else 0)
            else:
                assert serial==0
            nominated = bool(obs and obs[0] in methods)
            row = [identity,2*j,parent['opening'],parent['first'],domain,new,parent['goal'],target,
                   len(methods),sum(r[2] for r in proposals),int(nominated),move]
            for idx in choices:
                if idx>=2:
                    method,_,complete,transaction,step = proposals[idx-2]
                    assert complete
                    direction = -1 if parent['opening'] else (1 if step is None else step)
                    same = int(bool(obs and tuple(method)==obs[0]))
                else:
                    transaction = same = 0
                    # Keep inherited movement when neither policy emits an operation.
                    direction = move if not serial or parent['opening'] else 0
                row.extend([idx,direction,int(transaction),same])
            rows.append(tuple(row))
    assert len(rows)==len(ids) and next(old,None) is None
    return rows,domains


def measure(split,rows,domains):
    a = {k:np.array([r[k] for r in rows]) for k in HEAD}
    def col(k):
        return np.column_stack([a[arm+'_'+k] for arm in ARMS])
    index = col('index')
    observed = a['target']
    called = observed!=0
    active = index>=2
    exact = active & (index==observed[:,None])
    matched = np.where(called[:,None],exact,~active)
    wrong = active & ~exact
    transactional = wrong & col('transaction').astype(bool)
    changes = ((index!=index[:,:1]) & (active | active[:,:1]))
    old = q.load(q.PREV/'results.json')[split]
    result = dict(dialogues=len(np.unique(a['dialogue'])),decisions=len(rows),
                  candidates=int(a['count'].sum()),complete_candidates=int(a['ready'].sum()),
                  changed=changes.sum(0).tolist())
    if split=='soda':
        assert not called.any() and old['proposals'][2]==active[:,0].sum()
        return dict(result,proposals=active.sum(0).tolist(),transactional=transactional.sum(0).tolist())
    names = a['dialogue']
    uid,ix = np.unique(names,return_inverse=True)
    firsts = np.flatnonzero(a['turn']==0)
    assert len(firsts)==len(uid) and len(set(ix[firsts]))==len(uid)
    def reduce(x):
        v = np.ones((len(uid),x.shape[1]),bool)
        np.logical_and.at(v,ix,x)
        return v
    def any_turn(x):
        return np.bincount(ix,weights=x)>0
    alive = np.ones((len(uid),len(ARMS)),bool)
    reached = np.empty_like(matched)
    for i,j in enumerate(ix):
        assert a['turn'][i]==(a['turn'][i-1]+2 if i and ix[i-1]==j else 0)
        reached[i] = alive[j]
        alive[j] &= matched[i]
    assert np.array_equal(alive,reduce(matched))
    local = a['goal']>=2
    seq = reduce(np.where(local[:,None],exact,(col('move')==a['goal'][:,None])))
    opening = a['opening'].astype(bool)
    every = np.ones(len(uid),bool)
    multiple = np.bincount(ix,weights=called)>1
    paths = dict(complete=(every,alive),entry=(every,reduce(matched | ~opening[:,None])),
                 multiple=(multiple,alive),unseen=(any_turn(a['new']),alive),
                 sequence=(any_turn(local),seq),
                 first_wrong=(every,~reduce(~(reached & wrong))),
                 first_transaction=(every,~reduce(~(reached & transactional))))
    serial_ceiling = reduce(~called[:,None] | exact[:,:1])[:,0]
    menu_ceiling = reduce((observed!=1)[:,None])[:,0]
    assert np.all(alive<=menu_ceiling[:,None]) and np.all(serial_ceiling<=menu_ceiling)
    result['ceiling'] = dict(serial=int(serial_ceiling.sum()),all=int(menu_ceiling.sum()),
                             several=int(menu_ceiling[multiple].sum()))
    scopes = dict(all=called,entry=a['first']==1,local=local,switch=a['goal']==1)
    for key,mask in scopes.items():
        result['ceiling'][key+'_calls'] = dict(requested=int(mask.sum()),
            method=int(a['nominated'][mask].sum()),available=int((observed[mask]>=2).sum()),
            serial_exact=int(exact[mask,0].sum()))
    all_steps = np.ones(len(rows),bool)
    turns = dict(calls=(called,exact),wrong_all=(all_steps,wrong),wrong_transaction=(all_steps,transactional),
                 proposals=(all_steps,active),extra=(~called,active),first_call=(a['first']==1,exact),
                 switch=(a['goal']==1,exact),replayed=(called,reached & exact),
                 local_exact=(local,exact),local_wrong=(a['goal']>=0,wrong & (col('move')>=2)),
                 method=(called,col('method').astype(bool)))
    for groups,metrics in ((uid,paths),(names,turns)):
        result.update(stats(groups,{k:(mask,z[:,:,None]) for k,(mask,z) in metrics.items()},ARMS,PAIRS))
        for k,(m,z) in metrics.items():
            d = result[k]
            d['totals'] = z[m].sum(0).tolist()
            d['gained'] = (z[m] & ~z[m,:1]).sum(0).tolist()
            d['lost'] = (~z[m] & z[m,:1]).sum(0).tolist()
            if k in old and 'totals' in old[k]:
                assert d['n']==old[k]['n'] and d['totals'][0]==old[k]['totals'][2],k
    prev = q.load(q.HERE/'results.json')[split]
    assert result['first_wrong']['totals'][0]==prev['wrong']['totals'][0]
    assert result['first_transaction']['totals'][0]==prev['wrong_transaction']['totals'][0]
    assert result['unseen']['totals'][0]==prev['unseen']['totals'][0]
    by_domain = {}
    for i,domain in enumerate(domains):
        m = any_turn(a['domain']==i)
        if m.any():
            by_domain[domain] = dict(n=int(m.sum()),totals=alive[m].sum(0).tolist(),
                                     ceiling=int(menu_ceiling[m].sum()))
    assert sum(r['n'] for r in by_domain.values())==len(uid)
    result['opening_domain'] = by_domain
    return result


def decision(report):
    def delta(split,k,j):
        t = report[split][k]['totals']
        return t[j]-t[0]
    eligible = [arm for j,arm in enumerate(ARMS) if j and all(delta(s,'complete',j)>0
                and delta(s,'wrong_all',j)<=0 and delta(s,'wrong_transaction',j)<=0 for s in ('dev','test'))]
    support = (report['test']['complete']['joint-scores'][1]>0
               and report['dev']['complete']['joint-scores'][0]>0)
    return dict(eligible=eligible,benefit_of_binding=bool(support))


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    group = cli.add_mutually_exclusive_group()
    group.add_argument('--publish',action='store_true')
    group.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    path = HERE/'results.json'
    report = dict(protocol=PLAN,arms=list(ARMS),frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in SPLITS:
        tag = 'joint-transition-'+split
        if args.verify:
            saved = q.load(path)[split]
            digest,domains = saved['manifest'],saved['domains']
            rows = rows_from(tag,digest,HEAD)
        else:
            data,domains = manifest(split)
            rows = [dict(zip(HEAD,r,strict=True)) for r in data]
        result = measure(split,rows,domains)
        if args.publish:
            digest = publish('toolVSS/'+tag+'-v1',HEAD,data)
            assert rows_from(tag,digest,HEAD)==rows
        if args.publish or args.verify:
            result.update(manifest=digest,domains=domains)
        print(split,{k:(v.get('totals',v) if isinstance(v,dict) else v) for k,v in result.items()
                     if k not in ('opening_domain','domains')},flush=True)
        report[split] = result
    report.update(decision(report))
    print('Eligible',report['eligible'],'binding',report['benefit_of_binding'])
    if args.publish:
        path.write_text(json.dumps(report,indent=2)+'\n')
    if args.verify:
        assert report==q.load(path)
