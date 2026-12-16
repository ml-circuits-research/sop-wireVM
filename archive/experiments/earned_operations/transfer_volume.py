"""Apply a fixed per-fit cutoff to previously sealed hidden and visible scores."""
import argparse
import json
import numpy as np

from ledger import prepared, decisions, HEADER, PREFIX, publish, rows_from
from menus import STORE, HERE, q, pack, VIEWS
from assess import report
from calibrate import PLAN,SEEDS
from freeze_actions import NAMES

COLUMNS = ('dialogue','turn')+tuple(f'{k}_{s}' for s in SEEDS for k in ('hidden','visible','move'))
MODES = ('previous','current','transferred')
ORDER = NAMES[:4]+tuple(f'transferred_{s}' for s in SEEDS)
GROUPS = ([0],[1,2,3],[4,5,6])


def online(logp,menus,thresholds):
    """A row cannot depend on another row in this batch."""
    mask = np.zeros((len(menus),logp.shape[-1]),bool)
    for j,(_,menu) in enumerate(menus):
        mask[j,2:2+len(menu)]=[o[2] and not o[3] for o in menu]
    p = np.where(mask[:,None,:],np.exp(logp[:,1:4].astype(np.float64)),0.)
    top = p.max(-1)
    ok = (top>thresholds)&((p==top[...,None]).sum(-1)==1)
    return np.where(ok,p.argmax(-1),0)


def predictions(split,calibration):
    thresholds = [calibration['cutoffs'][str(s)]['value'] for s in SEEDS]
    frozen = q.load(HERE/'frozen.json')
    output = []
    for view in VIEWS:
        records,_,_,_,prob = prepared(split,view,frozen)
        menus = [step for _,steps in records for step in steps]
        output.append((menus,online(prob,menus,thresholds)))
    return output


def paired(split,ref,calibration):
    (h,hidden),(v,visible) = predictions(split,calibration)
    if split=='soda':
        original = None
    else:
        original = dict(q.source(split)[1])
    for i,r in enumerate(ref):
        uid,t = r['dialogue'],r['turn']
        call = original[uid][t+1][1] if original else None
        def outcome(idx,options):
            return decisions(np.stack((idx,idx),1),options,pack.label(options,call))%5
        a = outcome(hidden[i],h[i][1])
        b = outcome(visible[i],v[i][1])
        if t==0:
            assert np.array_equal(hidden[i],visible[i])
        silent = r['previous_silent_move']
        moves = [silent,silent]+[1 if opt[4] is None else opt[4] for opt in v[i][1]]
        direction = np.array(moves)[visible[i]]
        if silent<0:
            direction.fill(-1)
        yield uid,t,*np.stack((a,b,direction),axis=1).ravel().tolist()


def joined(ref,rows):
    for r,add in zip(ref,rows,strict=True):
        uid,t = r['dialogue'],r['turn']
        assert (uid,t)==tuple(add[:2])
        left = [r[a+'_'+item] for a in NAMES[:4] for item in ('hidden','visible','move','silent_move')]
        right = []
        for x,y,z in np.asarray(add[2:]).reshape(-1,3):
            assert 0<=x<=2 and 0<=y<=2
            right.extend((x+5 if x else 0,y+5 if y else 0,z,r['previous_silent_move']))
        yield *(r[k] for k in PREFIX),*left,*right


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    cal = q.load(HERE/'calibration.json')
    assert cal['protocol']==PLAN
    path = HERE/'online.json'
    info = dict(protocol=PLAN,calibration=q.sha((HERE/'calibration.json').read_bytes()),order=MODES,
                previous=q.sha((HERE/'results.json').read_bytes()))
    for split in pack.SPLITS:
        previous = q.load(HERE/'results.json')[split]
        ref = rows_from('earned-operations-'+split,previous['manifest'],HEADER)
        name = 'online-reads-'+split
        if args.verify:
            digest = q.load(path)[split]['manifest']
        else:
            rows = list(paired(split,ref,cal))
            digest = publish('toolVSS/'+name+'-v1',COLUMNS,rows)
        saved = rows_from(name,digest,COLUMNS)
        combined = joined(ref,(tuple(r[k] for k in COLUMNS) for r in saved))
        stats = report(split,combined,names=ORDER,groups=GROUPS,modes=MODES,online=True)
        for k,values in previous['read']['raw'].items():
            assert stats['read']['raw'][k][:4]==values[:4]
        info[split] = dict(stats,manifest=digest)
        print(split,stats['read']['mean'],flush=True)
    if args.verify:
        assert json.loads(json.dumps(info))==q.load(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
