"""Compare two role rankings at common destinations, with automatic labels joined last."""
import argparse
from collections import defaultdict
import json
import numpy as np

from acquisition import HERE,OUT,ORIGIN,ENTRY,ARMS,HELD,PLAN,MODES,Catalog,sha,load,corpus,observations
from score import stats
from frame_score import rows_from
from experiments.e37_planning.export import publish


HEAD = tuple('dialogue turn method width complete unseen call old new direction ready schedule prefix pair'.split())


def primary(r):
    return r['complete'] and r['width']>=2 and r['new']>0 and not r['call']


def pairs(rows):
    groups = defaultdict(list)
    for r in rows:
        if primary(r):
            groups[r['method'],r['turn']].append(r)
    used = set()
    count = 0
    for r in rows:
        if not primary(r) or r['dialogue'] in used:
            continue
        for other in groups[r['method'],r['turn']]:
            if other['dialogue'] in used or other['dialogue']==r['dialogue'] or other['new']&r['new']:
                continue
            count += 1
            r['pair'] = other['pair'] = count
            used.update((r['dialogue'],other['dialogue']))
            break


def ledger(split,seen):
    schema,ds = corpus(split)
    lib = Catalog(schema)
    moves = iter(load(ORIGIN/(split+'-moves.json')))
    ranks = iter(load(OUT/(split+'-rank.json')))
    keys,rows = [],[]
    for ordinal,(n,turns) in enumerate(ds):
        entry = True
        at,call = next(((j-1,c) for j,(_,c) in enumerate(turns) if c),(None,None))
        assert call or split=='soda'
        gold = lib.indices[call[0]] if call else -100
        fields = lib.methods[gold].required if call else ()
        complete = bool(call and set(fields)<=call[1].keys())
        for i in range(0,len(turns),2):
            direction,ready = next(moves)[MODES.index('anticipation')]
            if not entry:
                continue
            ranking = next(ranks)
            keys.append((n,i))
            entry = i!=at
            before = complete and entry
            y = observations(turns,i,fields,call[1]) if before else []
            old,new = [sum(a[k]<<j for j,a in enumerate(y)) for k in (0,1)]
            assert old&new==0
            r = dict(dialogue=str(ordinal) if split=='soda' else n,turn=i,method=gold,width=len(fields),
                     complete=int(complete),unseen=int(bool(call and call[0][0] not in seen)),call=int(i==at),
                     old=old,new=new,direction=direction,ready=ready,pair=0)
            for arm,j in zip(ARMS,ranking,strict=True):
                if j>=0:
                    assert direction>=0 and 0<=j<len(lib.methods[direction].required)>=2
                r[arm] = j if not ready else -1
            rows.append(r)
    assert next(moves,None) is None and next(ranks,None) is None
    assert sha(json.dumps(keys).encode())==load(HERE/(split+'.json'))['panel']
    pairs(rows)
    return rows


def outcomes(rows,social):
    vals = {k:np.asarray([r[k] for r in rows]) for k in HEAD}
    names = vals['dialogue']
    rank = np.stack([vals[m] for m in ARMS],axis=1)
    ask = rank>=0
    all_ = vals['turn']>=0
    if social:
        return stats(names,dict(exposure=(all_,ask[:,:,None])),ARMS,((1,0),))
    same = vals['direction']==vals['method']
    chosen = np.where(ask & same[:,None],1<<rank.clip(min=0),0)
    hit = (chosen & vals['new'][:,None])>0
    repeat = (chosen & vals['old'][:,None])>0
    other = ask & ~same[:,None]
    active = np.array([bool(primary(r)) for r in rows])
    earlier = (vals['call']==0)&(vals['complete']==1)
    known = vals['old']>0
    assert not (hit & repeat).any()
    metrics = dict(primary=(active,hit),unseen=(active & (vals['unseen']==1),hit),
                   known=(active & known,hit),repeated_known=(active & known,repeat),
                   repeated=(active,repeat),wrong_direction=(active,other),no_choice=(active,~ask),
                   repeated_earlier=(earlier,repeat),wrong_earlier=(earlier,other),
                   earlier_exposure=(earlier,ask),at_call=(vals['call']==1,ask))
    report = stats(names,{k:(s,v[:,:,None]) for k,(s,v) in metrics.items()},ARMS,((1,0),))
    ds,ix = np.unique(names,return_inverse=True)
    seq = np.ones((len(ds),2),bool)
    np.logical_and.at(seq,ix,hit | ~active[:,None])
    multi = np.bincount(ix,weights=active)>=2
    report.update(stats(ds,dict(trajectory=(multi,seq[:,:,None])),ARMS,((1,0),)))
    pair = vals['pair']
    ids = np.flatnonzero(pair>0)
    ids = ids[np.argsort(pair[ids])].reshape(-1,2)
    assert len(set(names[ids.flatten()]))==ids.size
    a,b = ids.T
    for k in ('method','turn','pair'):
        assert np.array_equal(vals[k][a],vals[k][b])
    assert not (vals['new'][a]&vals['new'][b]).any()
    both = hit[ids].all(1)
    assert not both[:,0].any()
    report.update(stats(np.arange(len(ids)),dict(both=(np.ones(len(ids),bool),both[:,:,None])),ARMS,((1,0),)))
    report['attribution'] = dict(primary=int(active.sum()),method=int((same&active).sum()),
                                waiting=int((active&same&(vals['ready']==0)).sum()),
                                comparable=[int((active&same&ask[:,j]).sum()) for j in range(len(ARMS))])
    return report


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    path = HERE/'results.json'
    fit = load(HERE/'fit.json')
    assert fit['protocol']==PLAN
    if not check:
        seen = {s['service_name'] for s in corpus('train')[0]}
        for s in HELD:
            assert sha((OUT/(s+'-rank.json')).read_bytes())==fit['frozen'][s]['sha256']
            assert sha((ORIGIN/(s+'-moves.json')).read_bytes())==load(ENTRY/'frozen.json')['moves'][s]
    result = dict(protocol=PLAN,arms=list(ARMS),results={})
    for s in HELD:
        tag = 'next-disclosure-'+s
        if check:
            digest = load(path)['results'][s]['manifest']
            rows = rows_from(tag,digest,HEAD)
        else:
            rows = ledger(s,seen)
            digest = publish('toolVSS/'+tag+'-v1',HEAD,[tuple(r[k] for k in HEAD) for r in rows])
            assert rows_from(tag,digest,HEAD)==rows
        metrics = outcomes(rows,s=='soda')
        metrics['manifest'] = digest
        result['results'][s] = metrics
        print(s,metrics.get('primary',metrics.get('exposure')),metrics.get('both'),flush=True)
    if check:
        assert result==load(path)
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
