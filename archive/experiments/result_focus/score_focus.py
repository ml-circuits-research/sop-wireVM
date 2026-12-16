"""Read sealed policy decisions, then compare operating behaviour and whole trajectories."""
from collections import defaultdict
import argparse
import json
import numpy as np
from replay_focus import ARMS,HERE,STORE,PLAN,SPLITS,q
from hidden import HEAD,COLUMNS,rows_from,publish,PARENT
from measure import paired

HEADER=('dialogue','turn')+tuple(k+'_'+name for k in ('visible','move','hidden') for name in ARMS)


def generate(split,previous):
    meta=q.load(HERE/'frozen.json')
    assert meta['protocol']==PLAN and meta['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert meta['arms']==list(ARMS)
    book=meta[split]
    blob=(STORE/(split+'-rollout.json')).read_bytes()
    assert q.sha(blob)==book['sha256']
    if split=='soda':
        schema,ds,_=q.data(split)
    else:
        schema,series=q.source(split)
        ds=dict(series)
    assert q.sha(json.dumps(list(ds)).encode())==book['order']
    tx={c.name:c.transactional for c in q.contracts(schema)}
    seq=iter(previous)
    for i,((uid,turns),groups) in enumerate(zip(ds.items(),json.loads(blob),strict=True)):
        name=str(i) if split=='soda' else uid
        assert len(groups)*2==len(turns)
        for t,(obs,shadow) in enumerate(groups):
            r=next(seq)
            assert name==r['dialogue'] and r['turn']==2*t
            call=turns[2*t+1][1]
            def code(a):
                if not a:
                    return 0
                method,args=tuple(a[0]),a[1]
                return 1+int(bool(call) and (method,args)==call[:2])+2*int(tx[method])
            visible=[code(a) for a,_ in obs]
            movement=[-1 if r['opening'] else m for _,m in obs]
            hidden=[-1]*len(ARMS) if shadow is None else [code(a) for a,_ in shadow]
            if r['opening']:
                assert all(a==obs[0] for a in obs)
                if shadow:
                    assert all(a==shadow[0] for a in shadow)
            yield name,2*t,*visible,*movement,*hidden
    assert next(seq,None) is None


def summary(split,previous,rows,arms=ARMS):
    groups=defaultdict(list)
    for r,s in zip(previous,rows,strict=True):
        assert (r['dialogue'],r['turn'])==(s['dialogue'],s['turn'])
        groups[r['dialogue']].append((r,s))
    original=q.load(PARENT/'results.json')[split]
    old={}
    if split!='soda':
        ref=q.load(HERE.parent/'language_core/hidden.json')
        old={r['dialogue']:r for r in rows_from('hidden-system-'+split,ref[split]['manifest'],COLUMNS)}
    counts=defaultdict(list)
    one=lambda:np.ones(len(arms),bool)
    def add(k,a):
        counts[k].append(a.astype(int))
    for uid,series in groups.items():
        full,seq,blind=one(),one(),one()
        wrong_at,blind_wrong,blind_tx=~one(),~one(),~one()
        calls=np.zeros(len(arms),int)
        for r,s in series:
            def values(tag):
                return np.array([s[tag+'_'+arm] for arm in arms])
            act,move,h=values('visible'),values('move'),values('hidden')
            exact=(act==2)|(act==4)
            wrong=(act==1)|(act==3)
            need=bool(r['target'])
            assert exact[0]==(r['scores_index']>=2 and r['target']==r['scores_index'])
            assert move[0]==r['scores_move'] and bool(act[0])==(r['scores_index']>=2)
            wrong_at |= full & wrong
            full &= exact if need else act==0
            add('proposals',act>0)
            add('wrong_all',wrong)
            add('wrong_transaction',act==3)
            if r['goal']>=2:
                add('local_exact',exact)
                seq &= exact
            else:
                seq &= move==r['goal']
            if r['goal']>=0:
                add('local_wrong',wrong&(move>=2))
            assert (h>=0).all()==blind.any()
            blind_wrong |= blind&((h==1)|(h==3))
            blind_tx |= blind&(h==3)
            match=(h==2)|(h==4)
            calls+=blind&match
            blind &= match if need else h==0
        if split=='soda':
            continue
        control=old[uid]
        assert blind[0]==(control['stop']==0) and blind_wrong[0]==(control['stop']>=2)
        assert calls[0]==control['matched'] and blind_tx[0]==bool(control['transaction'])
        for k,a in [('hidden',blind),('hidden_wrong',blind_wrong),('hidden_tx',blind_tx),
                    ('hidden_calls',calls),('complete',full),('first_wrong',wrong_at)]:
            add(k,a)
        if any(r['goal']>=2 for r,s in series):
            add('sequence',seq)
        if sum(bool(r['target']) for r,s in series)>1:
            add('hidden_multiple',blind)
        if any(r['new'] for r,s in series):
            add('hidden_unseen',blind)
    result={}
    for k,series in counts.items():
        x=np.stack(series)
        stats=dict(n=len(x),totals=x.sum(0).tolist())
        if k in ('hidden','complete','hidden_multiple','sequence','first_wrong','hidden_wrong','hidden_unseen'):
            stats['paired']={arm:paired(x[:,j]-x[:,0]) for j,arm in enumerate(arms) if j}
            if arms==ARMS:
                stats['semantic_first']=paired(x[:,2]-x[:,1])
        if k in original and isinstance(original[k],dict) and 'totals' in original[k]:
            assert stats['totals'][0]==original[k]['totals'][1] and stats['n']==original[k]['n'],k
        result[k]=stats
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    path=HERE/'results.json'
    obj=dict(protocol=PLAN,arms=list(ARMS),frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in SPLITS:
        ref=rows_from('joint-transition-'+split,q.load(PARENT/'results.json')[split]['manifest'],HEAD)
        tag='result-focus-'+split
        if args.verify:
            digest=q.load(path)[split]['manifest']
            rows=rows_from(tag,digest,HEADER)
        else:
            raw=list(generate(split,ref))
            rows=[dict(zip(HEADER,x,strict=True)) for x in raw]
        stats=summary(split,ref,rows)
        if not args.verify and not args.preview:
            digest=publish('toolVSS/'+tag+'-v1',HEADER,raw)
            assert rows_from(tag,digest,HEADER)==rows
        print(split,{k:v['totals'] for k,v in stats.items()},flush=True)
        obj[split]=dict(stats,manifest=None if args.preview else digest)
    if args.verify:
        assert obj==q.load(path)
    else:
        (STORE/'preview.json' if args.preview else path).write_text(json.dumps(obj,indent=2)+'\n')
