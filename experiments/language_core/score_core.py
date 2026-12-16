"""Compare vocabularies with the same proposals, stopping at the first divergence."""
import argparse
from collections import defaultdict
import json
import numpy as np

from hidden import q,HERE,PARENT,STORE,rows_from,HEAD,publish
from interventions import PLAN,profiles,TABLE

SCHEMA = ('dialogue','turn','arm','move','active','transaction','exact')
NEW = ('dialogue','turn','unseen')


def frozen():
    arms = {}
    for key,config in [('frozen',profiles()),('learned-frozen',q.load(HERE/'learned.json')['profiles'])]:
        group = q.load(HERE/(key+'.json'))
        assert group['protocol']==PLAN and group['base']==q.sha((HERE/'base.json').read_bytes())
        assert group['table']==q.sha(TABLE.read_bytes())
        assert group['profiles']==q.sha(json.dumps(config,sort_keys=True).encode())
        assert all(list(group[s])==list(config) for s in ('dev','test'))
        for arm in config:
            arms[arm] = {s:group[s][arm] for s in ('dev','test')}
    return arms


def changes(split,prior,arms):
    ds = dict(q.source(split)[1])
    services = {s['service_name'] for s in q.source('train')[0]}
    obs = [ds[r['dialogue']][r['turn']+1][1] for r in prior]
    unseen = [(r['dialogue'],r['turn'],1) for r,call in zip(prior,obs) if call and call[0][0] not in services]
    rows = []
    for j,(arm,files) in enumerate(arms.items()):
        blob = (STORE/(split+'-'+arm+'.json')).read_bytes()
        assert q.sha(blob)==files[split]['sha256']
        for i,idx,move,tx,method,values in json.loads(blob):
            r = prior[i]
            assert bool(method)==(idx>=2)
            exact = bool(method and obs[i] and (tuple(method),values)==obs[i][:2])
            rows.append((r['dialogue'],r['turn'],j,-1 if r['opening'] else move,
                         int(idx>=2),int(tx),int(exact)))
    return rows,unseen


def score(split,prior,arms,rows,new):
    old = q.load(PARENT/'results.json')[split]
    loc = {(s['dialogue'],s['turn']):i for i,s in enumerate(prior)}
    assert len(loc)==len(prior)
    unseen = np.zeros(len(prior),bool)
    for r in new:
        unseen[loc[r['dialogue'],r['turn']]]=True
    idx = np.array([r['scores_index'] for r in prior])
    target = np.array([r['target'] for r in prior])
    goal = np.array([r['goal'] for r in prior])
    def many(v):
        return np.repeat(v[:,None],len(arms),axis=1)
    active = many(idx>=2)
    exact = active & (idx==target)[:,None]
    move = many(np.array([r['scores_move'] for r in prior]))
    tx = many(np.array([r['scores_transaction'] for r in prior],bool))
    marks = set()
    for r in rows:
        i,j = loc[r['dialogue'],r['turn']],r['arm']
        assert (i,j) not in marks and 0<j<len(arms)
        marks.add((i,j))
        active[i,j],exact[i,j],move[i,j],tx[i,j] = r['active'],r['exact'],r['move'],r['transaction']
    assert len(marks)==sum(a[split]['diff'] for a in arms.values())
    assert not np.any(exact & ~active) and not np.any(unseen & (target==0))
    docs,ix = np.unique([r['dialogue'] for r in prior],return_inverse=True)
    opens = np.bincount(ix,weights=[r['new'] for r in prior])>0
    local = (goal>=2)
    haslocal = np.bincount(ix,weights=local)>0
    def all_steps(a):
        result = np.ones((len(docs),len(arms)),bool)
        np.logical_and.at(result,ix,a)
        return result
    correct = exact | (~active & (target==0)[:,None])
    paths = all_steps(correct)
    wrong = active & ~exact
    seq = all_steps(np.where(local[:,None],exact,move==goal[:,None]))
    cols = dict(local_exact=exact[local],local_wrong=(wrong & (move>=2))[goal>=0],
                sequence=seq[haslocal],complete=paths,unseen=paths[opens],new_calls=exact[unseen],
                wrong_all=wrong,wrong_transaction=wrong & tx)
    assert np.array_equal(opens,unseen[np.array([r['first']==1 for r in prior])][
        np.argsort(ix[np.array([r['first']==1 for r in prior])])])
    result = dict(denominators={k:len(v) for k,v in cols.items()},variants={})
    for i,label in enumerate(arms):
        totals = {k:int(v[:,i].sum()) for k,v in cols.items()}
        totals.update(gained=int((paths[:,i]&~paths[:,0]).sum()),lost=int((~paths[:,i]&paths[:,0]).sum()))
        result['variants'][label] = totals
        if not i:
            assert label=='full'
            for k,v in cols.items():
                if k!='new_calls':
                    assert old[k]['totals'][1]==totals[k] and old[k]['n']==len(v),k
    return result


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    path = HERE/'results.json'
    arms = frozen()
    report = dict(protocol=PLAN,arms=list(arms))
    for split in ('dev','test'):
        parent = q.load(PARENT/'results.json')[split]
        prior = rows_from('joint-transition-'+split,parent['manifest'],HEAD)
        diff,novel = 'language-core-'+split,'language-core-services-'+split
        if verify:
            digest,fresh = q.load(path)[split]['manifests']
        else:
            raw,names = changes(split,prior,arms)
            digest = publish('toolVSS/'+diff+'-v1',SCHEMA,raw)
            fresh = publish('toolVSS/'+novel+'-v1',NEW,names)
        rows = rows_from(diff,digest,SCHEMA)
        new = rows_from(novel,fresh,NEW)
        if not verify:
            assert raw==[tuple(r[k] for k in SCHEMA) for r in rows]
            assert names==[tuple(r[k] for k in NEW) for r in new]
        report[split] = dict(score(split,prior,arms,rows,new),manifests=[digest,fresh])
        print(split,report[split]['denominators'])
    for k in arms:
        print(k,*[list(report[s]['variants'][k].values())[:6] for s in ('dev','test')])
    if verify:
        assert report==q.load(path)
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
