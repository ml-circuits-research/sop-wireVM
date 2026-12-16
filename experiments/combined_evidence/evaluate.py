"""Audit combined vetoes on paired prefixes, plus actual hidden rollouts until divergence."""
import argparse
import json
from collections import defaultdict
import numpy as np
from run import HERE, STORE, ARMS, PLAN, SPLITS, choices, q, PARENT
from hidden import HEAD, COLUMNS, rows_from, publish
from measure import paired

BASE=('old','early','prudent','member')
HEADER=('dialogue','turn','old_move','new_move',*BASE,*('hidden_'+k for k in BASE))


def raw(split,ref):
    book=q.load(HERE/'frozen.json')
    assert book['protocol']==PLAN and book['arms']==list(ARMS)
    blob=(STORE/(split+'.json')).read_bytes()
    assert q.sha(blob)==book[split]['sha256']
    if split=='soda':
        schema,ds,_=q.data(split)
    else:
        schema,series=q.source(split)
        ds=dict(series)
    assert q.sha(json.dumps(list(ds)).encode())==book[split]['order']
    tx={c.name:c.transactional for c in q.contracts(schema)}
    prior=iter(ref)
    for order,((uid,turns),seq) in enumerate(zip(ds.items(),json.loads(blob),strict=True)):
        for j,(orig,new,a,b,p,m,masked) in enumerate(seq):
            t=2*j
            r=next(prior)
            assert (r['dialogue'],r['turn'])==(str(order) if split=='soda' else uid,t)
            if r['opening']:
                a=b=-1
            obs=turns[t+1][1]
            def encode(act):
                if not act:
                    return 0
                method,args=tuple(act[0]),act[1]
                return 1+int(bool(obs and (method,args)==obs[:2]))+2*int(tx[method])
            shadow=(-1,)*4 if masked is None else (encode(masked[0]),encode(masked[1]),*masked[2:])
            yield (r['dialogue'],t,a,b,encode(orig),encode(new),p,m,*shadow)
    assert next(prior,None) is None


def counts(split,ref,rows):
    n=len(ARMS)
    measures=defaultdict(list)
    hidden={}
    if split!='soda':
        digest=q.load(HERE.parent/'language_core/hidden.json')[split]['manifest']
        hidden={r['dialogue']:r for r in rows_from('hidden-system-'+split,digest,COLUMNS)}
    groups=defaultdict(list)
    for r,s in zip(ref,rows,strict=True):
        assert (r['dialogue'],r['turn'])==(s['dialogue'],s['turn'])
        groups[r['dialogue']].append((r,s))
    def count(key,x):
        measures[key].append(np.array(x,int))
    for uid,steps in groups.items():
        multiple=sum(bool(r['target']) for r,s in steps)>1
        local=any(r['goal']>=2 for r,s in steps)
        seq=np.ones(n,bool)
        old_live=np.ones(n,bool)
        blind_live=np.ones(n,bool)
        errors=np.zeros(n,bool)
        blind_errors=np.zeros(n,bool)
        blind_tx=np.zeros(n,bool)
        ceiling=blind_ceiling=True
        for r,s in steps:
            needs=bool(r['target'])
            o,e,p,m=(s[k] for k in BASE)
            codes=np.array([x or 0 for x in choices(o,e,p,m)])
            assert bool(o)==(r['scores_index']>=2)
            assert (o in (2,4))==(r['scores_index']>=2 and r['scores_index']==r['target'])
            good=(codes==2)|(codes==4)
            wrong=(codes==1)|(codes==3)
            move=np.array([s['old_move'],*([s['new_move']]*(n-1))])
            if e and not r['opening']:
                move[1:]=np.where(codes[1:]==0,0,move[1:])
            if r['goal']>=2:
                count('local_exact',good)
                seq &= good
            else:
                seq &= move==r['goal']
            if r['goal']>=0:
                count('local_wrong',wrong & (move>=2))
            count('proposals',codes>0)
            count('wrong_all',wrong)
            count('wrong_transaction',codes==3)
            errors |= old_live & wrong
            old_live &= good if needs else codes==0
            if needs and not good[1]:
                ceiling=False
            h=tuple(s['hidden_'+k] for k in BASE)
            assert (h[0]>=0)==(any(blind_live) or blind_ceiling)
            if h[0]<0:
                continue
            z=np.array([v or 0 for v in choices(*h)])
            assert r['turn'] or (z==codes).all()
            success=(z==2)|(z==4)
            blind_errors |= blind_live & ((z==1)|(z==3))
            blind_tx |= blind_live & (z==3)
            blind_live &= success if needs else z==0
            if needs and not success[1]:
                blind_ceiling=False
        if split=='soda':
            continue
        assert blind_live[0]==(hidden[uid]['stop']==0)
        assert blind_errors[0]==(hidden[uid]['stop']>=2)
        count('complete',old_live)
        count('hidden',blind_live)
        count('first_wrong',errors)
        count('hidden_wrong',blind_errors)
        count('hidden_transaction',blind_tx)
        if multiple:
            count('hidden_multiple',blind_live)
        if local:
            count('sequence',seq)
        assert np.all(old_live[1:]<=ceiling) and np.all(blind_live[1:]<=blind_ceiling)
        count('oracle',[ceiling,blind_ceiling,ceiling and old_live[0],blind_ceiling and blind_live[0]])
    result={}
    for key,series in measures.items():
        x=np.stack(series)
        totals=x.sum(0).tolist()
        if key=='oracle':
            result['veto_bounds']=dict(visible=totals[0],hidden=totals[1],visible_overlap=totals[2],hidden_overlap=totals[3])
            continue
        value=dict(n=len(x),totals=totals)
        if key in ('complete','hidden','first_wrong','hidden_wrong','hidden_multiple','sequence','hidden_transaction'):
            value.update(changes=[paired(x[:,i]-x[:,0]) for i in range(1,n)],retained=(x*x[:,0:1]).sum(0).tolist())
        result[key]=value
    previous=q.load(HERE.parent/'shared_names/results.json')[split]
    if split!='soda':
        for key in ('complete','sequence','first_wrong','wrong_all','wrong_transaction','local_exact','local_wrong'):
            assert result[key]['totals'][:2]==previous[key]['totals'][::2],(key,result[key]['totals'],previous[key]['totals'])
    else:
        assert result['proposals']['totals'][:2]==previous['proposals'][::2]
    return result


if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--verify',action='store_true')
    arg.add_argument('--preview',action='store_true')
    args=arg.parse_args()
    path=HERE/'results.json'
    past=q.load(path) if args.verify else {}
    result=dict(protocol=PLAN,arms=list(ARMS),frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in SPLITS:
        name='combined-evidence-'+split
        ref=rows_from('joint-transition-'+split,q.load(PARENT/'results.json')[split]['manifest'],HEAD)
        if args.verify:
            digest=past[split]['manifest']
            rows=rows_from(name,digest,HEADER)
        else:
            items=list(raw(split,ref))
            rows=[dict(zip(HEADER,row,strict=True)) for row in items]
        stats=counts(split,ref,rows)
        if not args.verify and not args.preview:
            digest=publish('toolVSS/'+name+'-v1',HEADER,items)
            assert rows_from(name,digest,HEADER)==rows
        result[split]=dict(stats,manifest=None if args.preview else digest)
        print(split,{k:r.get('totals',r) for k,r in stats.items()},flush=True)
    if args.verify:
        assert result==past
    else:
        (STORE/'preview.json' if args.preview else path).write_text(json.dumps(result,indent=2)+'\n')
