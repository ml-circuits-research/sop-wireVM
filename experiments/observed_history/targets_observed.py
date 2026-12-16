"""Publish only changed target records and verify the reconstructed demonstration set."""
import argparse
import json
from itertools import groupby

import numpy as np

from hidden import publish, rows_from
from train_observed import HERE, PLAN, STORE, pack, q, side

BASE = ('dialogue','turn','fold','options','complete_mask','target')
HEADER = ('dialogue','turn','options','complete_mask','target')
TAG = 'observed-history-train'


def changed(old,meta):
    path = STORE/'train.npz'
    labels = STORE/'targets.json'
    assert q.sha(path.read_bytes())==meta['inputs'] and q.sha(labels.read_bytes())==meta['targets']
    with np.load(path,allow_pickle=False) as data:
        ready = data['features'][:,0]
        offsets = data['steps']
    count = 0
    for uid,series in q.load(labels):
        for j,y in enumerate(series):
            a,b = offsets[count:count+2]
            flags = sum(int(flag)<<i for i,flag in enumerate(ready[a:b]))
            record = (uid,2*j,int(b-a),flags,y)
            current = old[count]
            assert record[:2]==(current['dialogue'],current['turn'])
            if record!=tuple(current[k] for k in HEADER):
                assert j>0
                yield record
            count += 1
    assert count==len(old)==len(offsets)-1


def check(old,changes,fit):
    updated = {(r['dialogue'],r['turn']):r for r in changes}
    assert len(updated)==len(changes)
    paths,added,removed,reachable,total = 0,0,0,0,0
    for uid,group in groupby(old,lambda r:r['dialogue']):
        paths += 1
        ok = True
        for r in group:
            assert side(uid)==r['fold']
            s = updated.pop((uid,r['turn']),r)
            if s is not r:
                assert r['turn']>0 and any(r[k]!=s[k] for k in HEADER)
            y = s['target']
            assert (y==0)==(r['target']==0)
            assert 0 <= s['complete_mask'] < 1<<s['options']
            assert y in (0,1) or (y>=2 and s['complete_mask'] & (1<<(y-2)))
            added += int(y>=2 and r['target']==1)
            removed += int(y==1 and r['target']>=2)
            total += s['options']
            ok &= y!=1
        reachable += ok
    assert not updated and fit['protocol']==PLAN
    assert (paths,added,removed,total)==tuple(fit[k] for k in ('dialogues','gained','lost','candidates'))
    assert fit['turns']==len(old) and fit['waits']==sum(r['target']==0 for r in old)
    assert fit['available']==sum(r['target']>=2 for r in old)+added-removed
    return dict(changed=len(changes),turns=len(old),dialogues=paths,reachable_paths=reachable,
                gained_calls=added,lost_calls=removed)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    path = HERE/'targets.json'
    parent = q.load(pack.HERE/'targets.json')['manifest']
    old = rows_from('joint-transition-train',parent,BASE)
    meta = q.load(HERE/'fit.json')
    if args.verify:
        digest = q.load(path)['manifest']
    else:
        digest = publish('toolVSS/'+TAG+'-v1',HEADER,list(changed(old,meta)))
    updates = rows_from(TAG,digest,HEADER)
    obj = dict(parent=parent,manifest=digest,**check(old,updates,meta))
    if args.verify:
        assert q.load(path)==obj
    else:
        path.write_text(json.dumps(obj,indent=2)+'\n')
    print(obj)
