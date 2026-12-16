"""Compare proposals at a common count and a separately fixed online decision."""
import argparse
import json

import numpy as np

from check_paths import check,baseline
from elicited import STOP,UNKNOWN,WRONG,EXACT,HERE
from free_run import q,STORE,PLAN,KEYS,SEEDS,SEALED,value
from score_actions import rows_from,publish
from repeat_scores import estimates

RESULT=HERE/'results.json'
N=len(SEEDS)
METRICS=('stop','unknown','wrong','exact')
NAMES=('before_interpretation','parent','menu_fixed','roles_fixed','menu_online','roles_online','ideal_fixed')


def social():
    # The opening never qualifies. Restore all rows directly from the parent run.
    return [dict(zip(KEYS,(*ref,0,-1,0,0,0,opening,0,0),strict=True)) for old,ref,opening in baseline('soda')]


def grouped(a):
    return np.array(a).reshape(-1,N)


def order(rows):
    ties=[q.sha(r['dialogue'].encode()) for r in rows]
    return [np.array(sorted(range(len(rows)),key=lambda i:(-value(rows[i][key]),ties[i])),np.int64)
            for key in ('menu_bits','role_bits')]


def propose(rows):
    ranks=[]
    chosen=np.zeros((len(rows),5),bool)
    for j in range(N):
        positions=np.array([i for i in range(j,len(rows),N) if rows[i]['candidate']],np.int64)
        group=[rows[i] for i in positions]
        y=np.array([r['correct'] for r in group],int)
        old=np.array([int(bool(r['picked'])) for r in group])
        n=int(old.sum())
        sorts=order(group)
        ranks.append((positions//N,y,old,sorts))
        for k,idx in enumerate((*sorts,np.argsort(-y,kind='stable'))):
            chosen[positions[idx[:n]],k if k<2 else 4]=True
        for k,name in enumerate(KEYS[-2:]):
            chosen[positions,2+k]=[value(r[name])>0 for r in group]
    return chosen,ranks


def quota_bootstrap(size,ranks):
    """Recompute both rankings and the parent's count inside every dialogue bootstrap."""
    rng=np.random.default_rng(731)
    ids=np.unique(np.concatenate([v[0] for v in ranks]))
    rates=np.array([1/size]*len(ids)+[1-len(ids)/size])
    boot=[]
    for start in range(0,10000,250):
        weights=rng.multinomial(size,rates,size=250)[:,:-1].astype(np.int32)
        wins=np.zeros((250,3),np.int32)
        for indices,y,old,sorts in ranks:
            w=weights[:,np.searchsorted(ids,indices)]
            limit=(w*old).sum(1,dtype=np.int32)
            wins[:,0]+=(w*(old*y)).sum(1,dtype=np.int32)
            for j,rank in enumerate(sorts,1):
                ordered=w[:,rank]
                end=ordered.cumsum(1,dtype=np.int32)
                count=np.clip(limit[:,None]-end+ordered,0,ordered)
                wins[:,j]+=(count*y[rank]).sum(1,dtype=np.int32)
        boot.append(wins)
    samples=np.concatenate(boot)
    return {k:[round(float(z)/N,3) for z in np.percentile(samples[:,i]-samples[:,j],[2.5,97.5])]
            for k,i,j in (('roles_vs_parent',2,0),('roles_vs_menu',2,1),('menu_vs_parent',1,0))}


def evaluate(rows,previous):
    chosen,ranks=propose(rows)
    n=len(rows)//N
    y=np.array([r['correct'] for r in rows])
    parent=np.array([r['status'] for r in rows])
    calls=np.where(y[:,None]>0,EXACT,WRONG)
    revised=np.where(y[:,None]<0,parent[:,None],np.where(chosen,calls,STOP))
    status=np.column_stack((previous,parent,revised)).reshape((n,N,len(NAMES)))
    def count(mask):
        return dict(runs=int(mask.sum()),dialogues=int(mask.any(axis=1).sum()),seeds=mask.sum(0).astype(int).tolist())
    def totals(mask):
        z=status[mask]
        assert len(z)
        report={}
        for k,name in enumerate(NAMES):
            per_seed=np.stack([(z[:,:,k]==code).sum(0) for code in range(4)],axis=1)
            assert np.all(per_seed.sum(1)==len(z))
            report[name]=dict(zip(METRICS,per_seed.mean(0).tolist(),strict=True))
        return dict(dialogues=len(z),means=report)
    new=grouped([r['new'] for r in rows])[:,0].astype(bool)
    depth=grouped([r['depth'] for r in rows])[:,0]
    summary=dict(all=totals(depth>0),interventions=totals(depth>1),long=totals(depth>2),unseen=totals(new))
    scores=summary['all']['means']
    for k in ('menu_fixed','roles_fixed','ideal_fixed'):
        for seed in range(N):
            z=status[:,seed]
            assert (z[:,NAMES.index(k)]>=WRONG).sum()==(z[:,1]>=WRONG).sum()
    assert np.all((status[:,:,1:]==UNKNOWN)==(status[:,:,1:2]==UNKNOWN))
    for k in ('menu_fixed','roles_fixed'):
        assert scores[k]['exact']<=scores['ideal_fixed']['exact']
    eligible=grouped(y>=0)
    old=grouped(parent>=WRONG)
    eligible_exact=grouped(y==1)
    detail={}
    for key,mask in (('eligible',eligible),('accepted',eligible&old),
                     ('accepted_exact',eligible&old&eligible_exact),('missed_exact',eligible&~old&eligible_exact)):
        detail[key]=count(mask)
    for k in ('menu_fixed','roles_fixed','menu_online','roles_online'):
        v=status[:,:,NAMES.index(k)]
        detail[k]=dict(recovered=count((v==EXACT)&~old),lost=count((v==STOP)&old&eligible_exact),
                       errors_added=count((v==WRONG)&~old),errors_prevented=count((v==STOP)&old&~eligible_exact))
    online={}
    for key,a,b in (('roles_vs_parent',1,5),('roles_vs_menu',4,5),('roles_vs_prior',0,5),
                    ('menu_vs_parent',1,4),('menu_vs_prior',0,4)):
        online[key]={name:estimates(status[:,:,[a,b]]==i) for i,name in enumerate(METRICS) if i in (EXACT,WRONG)}
    return dict(summary=summary,decisions=detail,online=online,
                equal_count_intervals=quota_bootstrap(n,ranks))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    result=dict(design=PLAN,sealed=q.sha(SEALED.read_bytes()),seeds=list(SEEDS))
    for split in ('dev','test','soda'):
        tag='proposal-evidence-'+split
        if split=='soda':
            rows=social()
            digest=None
        else:
            if not verify:
                frozen=q.load(STORE/(split+'.json'))
                check(split,[dict(zip(KEYS,row,strict=True)) for row in frozen])
                digest=publish('toolVSS/'+tag+'-v1',KEYS,frozen)
            else:
                digest=q.load(RESULT)[split]['manifest']
            rows=rows_from(tag,digest,KEYS)
        previous=check(split,rows)
        if split=='soda':
            assert not any(r['candidate'] for r in rows)
            result[split]=dict(dialogues=len(rows)//N,contact=sum(r['kind']>0 for r in rows)/N,
                               immediate=sum(r['kind']%4==3 for r in rows)/N)
            print(split,result[split],flush=True)
        else:
            score=evaluate(rows,previous)
            print(split,score['summary']['all'],score['equal_count_intervals'],flush=True)
            result[split]=dict(manifest=digest,**score)
    if verify:
        assert q.load(RESULT)==result
    else:
        RESULT.write_text(json.dumps(result,indent=2)+'\n')
