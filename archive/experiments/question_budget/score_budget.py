"""Rebuild outcome counts and paired contrasts from versioned, dialogue-level decisions."""
import argparse
import json
import numpy as np
from assess import contrast
from score_changes import rows_from,publish
from replay_budget import HERE,STORE,PLAN,FIELDS,q,logs,plain,r
from prepare_pending import joint
from replay_starts import ORDER,CONFIGS
from train_volume import PLAN as VOLUME
from call_limits import HEADER as CALLS
from opening_support import HEADER as OPENING

LABELS=(*CONFIGS,)
PANELS=('dev','test','soda')
LIMITS=('dialogue','permitted','groupable','new_service')


def check(split,tag,header,meta,output,prior,create):
    name='question-budget-'+tag+'-'+split
    if prior:
        digest=prior[name]
    else:
        items=create()
        if meta:
            raw=json.dumps(items,separators=(',',':')).encode()
            assert q.sha(raw)==meta['sha256'] and len(items)==meta['n']
        digest=publish('toolVSS/'+name+'-v1',header,items)
    output[name]=digest
    data=[[v[k] for k in header] for v in rows_from(name,digest,header)]
    if meta:
        assert q.sha(json.dumps(data,separators=(',',':')).encode())==meta['sha256']
        assert len(data)==meta['n']
    keys=[v[0] for v in data]
    assert len(set(keys))==len(keys)
    return keys,np.array([v[1:] for v in data],int)


def limits(split,keys):
    # Necessary conditions for a route to the first call in the host.
    known={v['service_name'] for v in q.source('train')[0]}
    methods={c.name:c for c in q.contracts(q.source(split)[0])}
    data=dict(q.source(split)[1])
    items={}
    for uid,turns,steps in logs(split):
        name=data[uid][2*len(steps)-1][1][0]
        supported=not methods[name].transactional and all(plain(s) and len(s.action.fields)<=3 for s in steps[:-1])
        reduce_to_one=supported and joint(turns,steps)
        items[uid]=(uid,int(supported),int(reduce_to_one),int(name[0] not in known))
    return [items[uid] for uid in keys]


def measure(values):
    a=np.asarray(values,int)
    if a.shape[1]==15:
        return a.sum(0).reshape(5,3).tolist()
    assert a.shape[1]==5
    def delta(i,j):
        d=a[:,i]-a[:,j]
        return dict(paired=contrast(d),gained=int((d>0).sum()),lost=int((d<0).sum()))
    return dict(counts=a.sum(0).tolist(),extended=delta(2,1),half_over_quarter=delta(4,3),
                full_over_half=delta(1,4))


def full(calls):
    count,writes,first=calls[:,:3].T
    status,detail,matched,blocked=calls[:,3:].reshape(-1,2,4).transpose(2,0,1)
    ok=status==0
    assert np.isin(status,range(3)).all() and np.isin(detail,range(6)).all()
    assert np.array_equal(status==1,detail!=0) and (matched[ok]==np.broadcast_to(count[:,None],ok.shape)[ok]).all()
    assert not ok[writes>0,1].any()
    def by(mask):
        return dict(n=int(mask.sum()),exact=ok[mask].sum(0).tolist(),wrong=(status[mask]==1).sum(0).tolist(),
                    omitted=(status[mask]==2).sum(0).tolist(),package_minus_base=contrast(
                        ok[mask,1].astype(int)-ok[mask,0]))
    metrics=dict(all=by(count>0),read_only=by(writes==0),single=by((count==1)&(writes==0)),
                 several=by((count>1)&(writes==0)),needs_write=by(writes>0),first_write=int(first.sum()),
                 omitted_at_write=((status==2)&(blocked==1)).sum(0).tolist())
    for i,key in enumerate(('off_schedule','method','optional_missing','optional_extra','other_arguments'),1):
        metrics[key]=(detail==i).sum(0).tolist()
    return metrics


def first(rows,depth,cap,calls):
    strict,old,n,end,changed,m,reverse,rev_changed=rows.transpose(2,0,1)
    assert np.array_equal(changed,rev_changed) and np.isin(changed,[0,1]).all()
    assert np.isin([old,end,reverse],range(4)).all()
    assert ((changed==0)|((old==r.DIFFERENT)&(depth[:,None]>=2))).all()
    ok=(end==0)&(reverse==0)
    wrong=(end==1)|(reverse==1)
    alt=changed.astype(bool)
    assert np.array_equal(ok&~alt,old==0)
    permitted,can_merge,unseen=cap.astype(bool).T
    assert not ok[~permitted].any() and not (permitted&(calls[:,2]>0)).any()
    needs_questions=(depth>1)&permitted&~can_merge
    deep=ok&(n>1)&(m>1)
    assert np.array_equal(deep[needs_questions],ok[needs_questions])
    masks={'all':depth>=0,'long':depth>=2,'supported':permitted,'requires_several':needs_questions,
           'single_read_dialogue':(calls[:,0]==1)&(calls[:,1]==0),'unseen_service':unseen}
    results={}
    for key,mask in masks.items():
        rates=dict(complete=ok,wrong=wrong,after_two=deep)
        if key in ('all','requires_several'):
            rates.update(recorded=old==0,changed=alt,alternative=ok&alt,
                         obtained=(n>0)&(m>0),obtained_two=(n>1)&(m>1),
                         direct=ok&(n==0)&(m==0),recorded_wrong=old==1,
                         unsupported=~wrong&((end==2)|(reverse==2)),
                         stop_without_wrong_or_unknown=~ok&~wrong&(end!=2)&(reverse!=2))
            assert np.all(sum(v.astype(int) for v in (ok,wrong,rates['unsupported'],
                rates['stop_without_wrong_or_unknown']))==1)
        results[key]=dict(n=int(mask.sum()),**{k:measure(v[mask]) for k,v in rates.items()})
    return results


def openings(data,mask,control):
    kind,n,overlap,other,taken=data.T
    assert np.array_equal(taken==1,control[:,2]>0)
    assert np.all((overlap>=0)&(overlap<=n)) and np.array_equal(n>0,kind==2)
    assert np.all((taken==0)|((overlap==n)&(kind==2)))
    extra=(kind==2)&(taken==0)
    groups=dict(obtained=taken==1,stop=kind==0,early_read=kind==1,
                recorded_fields_without_reply=extra&(overlap==n),
                mixed=extra&(overlap<n)&(overlap>0),
                other_fields=extra&(overlap==0)&(other==0),other_service=extra&(other==1))
    assert np.all(sum(g.astype(int) for g in groups.values())==1)
    return {k:dict(n=int(m.sum()),**{key:int(g[m].sum()) for key,g in groups.items()})
            for k,m in [('all',np.ones(len(mask),bool)),('requires_several',mask)]}


def main(verify):
    path=HERE/'results.json'
    old=q.load(path) if verify else {}
    manifests={}
    runs=q.load(HERE/'sealed.json')
    volume=q.load(HERE/'volume-sealed.json')
    starts=q.load(HERE/'starts.json')
    assert starts['plan']==runs['plan']==PLAN and starts['volume']==volume['plan']==VOLUME
    assert runs['fit']==starts['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert volume['fit']==starts['sizes']==q.sha((HERE/'volume-fit.json').read_bytes())
    assert tuple(starts['order'])==ORDER
    assert runs['control']==volume['control']==q.sha((HERE.parent/'question_sources/results.json').read_bytes())
    meta={k:q.sha((HERE/k).read_bytes()) for k in ('calls.json','sealed.json','volume-sealed.json',
                                                 'starts.json','training-fit.json','opening.json')}
    out=dict(labels=list(LABELS),reports=meta,manifests=manifests)
    for split in PANELS:
        def table(tag,header,info,fn):
            return check(split,tag,header,info,manifests,old.get('manifests'),fn)
        def read(tag,info,folder,configs):
            prefix=('dialogue',) if split=='soda' else ('dialogue','depth','width')
            names=tuple(configs) if split=='soda' else tuple(s+'_'+k for s in configs for k in FIELDS)
            return table(tag,(*prefix,*names),info[split],lambda:q.load(STORE/folder/(split+'.json')))
        ids,a=read('passes',runs,'',LABELS[:3])
        vb,b=read('volume',volume,'volume',('quarter','half','usual'))
        vc,c=read('starts',starts,'starts',ORDER)
        assert ids==vb==vc
        if split=='soda':
            assert np.array_equal(a[:,1],b[:,2]) and np.isin(np.column_stack((a,b,c)),(0,1)).all()
            out[split]=dict(n=len(ids),any_service=measure(np.column_stack((a,b[:,:2]))),starts=measure(c))
            continue
        ck,calls=table('calls',CALLS,q.load(HERE/'calls.json')[split],lambda:q.load(STORE/(split+'-calls.json')))
        lk,cap=table('limits',LIMITS,None,lambda:limits(split,ids))
        assert ids==ck==lk and np.array_equal(a[:,:2],b[:,:2]) and np.array_equal(a[:,:2],c[:,:2])
        depth,width=a[:,:2].T
        assert (width<=depth).all() and (width!=1).all()
        aa,bb,cc=(v[:,2:].reshape(len(ids),-1,len(FIELDS)) for v in (a,b,c))
        assert np.array_equal(aa[:,1],bb[:,2])
        both=np.concatenate((aa,bb[:,:2]),1)
        out[split]=dict(full=full(calls),first=first(both,depth,cap,calls),starts=first(cc,depth,cap,calls))
        ask=(depth>0)&(cap[:,0]==1)
        query_keys,query=table('opening',OPENING,q.load(HERE/'opening.json')[split],
                               lambda:q.load(STORE/(split+'-opening.json')))
        assert query_keys==[uid for uid,take in zip(ids,ask,strict=True) if take]
        out[split]['opening']=openings(query,((depth>1)&(cap[:,1]==0))[ask],aa[ask,1])
        print(split,out[split]['full'],out[split]['first']['requires_several'],flush=True)
    if verify:
        assert out==old
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    main(parser.parse_args().verify)
