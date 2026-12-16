"""Recompute every comparison from the paired dialogue records."""
import argparse
from collections import Counter
from itertools import groupby
import json
from math import factorial
import numpy as np
from assess import contrast
from replay_sources import (PLAN,HERE,STORE,BRANCH,STRICT,ARMS,PREVIOUS,r,q,p,rows_from)
from score_changes import publish

TRAIN=('dialogue','permutation','exchanges','axis','width','choice')


def paired(x):
    a=x.astype(int)
    return dict(counts=a.sum(0).tolist(),**{'vs_'+k:contrast(a[:,2]-a[:,i])
                                         for i,k in enumerate(ARMS) if i!=2})


def strict(rows,split):
    old=q.load(PREVIOUS/'results.json')[split]['strict']
    ledger=rows_from('partial-answers-'+split+'-strict',old['manifest'],p.STRICT)
    assert [v['dialogue'] for v in ledger]==[row[0] for row in rows]
    x=np.asarray([v[1:] for v in rows],int).reshape(len(rows),4,2)
    assert np.array_equal(x[:,0],[[v['change_steps'],v['change_end']] for v in ledger])
    assert np.array_equal(x[:,2],np.where(x[:,2,0:1]<2,x[:,3],x[:,2]))
    steps,end=x.transpose(2,0,1)
    assert np.all((steps>0)==(steps[:,:1]>0)) and np.isin(end,range(4)).all()
    done=end==r.CORRECT
    return dict(n=len(rows),complete=paired(done),wrong=paired(end==r.WRONG),
                after_question=paired(done&(steps>0)),multiple=paired(done&(steps>1)),
                stopped=paired(end==r.STOP),unmatched=paired(end==r.DIFFERENT))


def branch(rows,split):
    old=q.load(PREVIOUS/'results.json')[split]['branch']
    ref=rows_from('partial-answers-'+split+'-branch',old['manifest'],p.BRANCH)
    for row,item in zip(rows,ref,strict=True):
        assert row[:4]==[item[k] for k in ('dialogue','order','size','opening')]
        assert row[6:9]==[item[k] for k in ('change_matched','change_end','change_full')]
    grouped=[]
    exits={arm:Counter() for arm in ARMS}
    labels={r.WRONG:'wrong',r.DIFFERENT:'request',r.STOP:'stop'}
    for uid,group in groupby(rows,key=lambda row:row[0]):
        data=np.array([v[1:] for v in group])
        order,size,opened=data[:,:3].T
        n=size[0]
        assert 2<=n<=3 and (size==n).all() and np.array_equal(order,np.arange(factorial(n)))
        assert (opened==opened[0]).all()
        a,read,step,end,full=data[:,3:].reshape(len(order),4,5).transpose(2,0,1)
        assert np.isin(end,range(4)).all() and ((step>=0)&(step<n)).all()
        assert (full==full[:1]).all() and full[0,2]==full[0,3]
        done=end==r.CORRECT
        assert np.array_equal(done,(step==n-1)&read.astype(bool))
        # A dialogue can have different failure modes in different orders.
        # Count it once at the earliest stage that fails in any order.
        for k,arm in enumerate(ARMS):
            early=step[:,k]<n-1
            if not opened[0]:
                key='opening'
            elif done[:,k].all():
                key='complete'
            else:
                stage='followup' if early.any() else (
                    'revised_exact' if a[:,k].all() else 'revised_inexact')
                failures=end[early if early.any() else ~done[:,k],k]
                key=stage+'_'+'_'.join(labels[v] for v in sorted(set(failures)))
            exits[arm][key]+=1
        grouped.append((opened[0],a.all(0),a.any(0),read.all(0),done.all(0),
                        (end==r.WRONG).any(0),(step==n-1).all(0),full[0]))
    opened,assigned,ever,reader,done,wrong,asked,full=map(np.array,zip(*grouped))
    use=opened[:,None].astype(bool)
    # Descriptive only. This subset requires every arm to reach the very
    # same final observation by asking its own questions in every order.
    shared=(asked&use).all(axis=1)
    assert len(opened)==old['n'] and int(opened.sum())==old['opened']
    assert int((done&use)[:,0].sum())==old['complete']['counts'][3]
    for k,arm in enumerate(ARMS):
        assert sum(exits[arm].values())==len(opened)
        assert exits[arm]['complete']==int((done&use)[:,k].sum())
    return dict(n=len(opened),opened=int(opened.sum()),assignment=paired(assigned),
                assignment_order_sensitive=paired(ever&~assigned),read=paired(reader),
                complete=paired(done&use),wrong=paired(wrong&use),all_requests=paired(asked&use),
                full=paired(full&use),shared_requests=int(shared.sum()),
                shared_assignments=paired(assigned[shared]),shared_read=paired(reader[shared]),
                assignment_with_opening=paired(assigned&use),
                assigned_after_requests=paired(assigned&use&asked),
                assigned_and_done=paired(assigned&done&use),
                done_without_assignment=paired(~assigned&done&use),exits=exits)


def check(name,columns,record,expected,split=None,assess=None):
    tag='question-sources-'+name
    if expected:
        digest=expected
    else:
        blob=(STORE/(name+'.json')).read_bytes()
        assert q.sha(blob)==record['sha256']
        data=json.loads(blob)
        if assess:
            assess(data,split)
        digest=publish('toolVSS/'+tag+'-v1',columns,data)
    rows=[[v[k] for k in columns] for v in rows_from(tag,digest,columns)]
    assert len(rows)==record['n']
    assert q.sha(json.dumps(rows,separators=(',',':')).encode())==record['sha256']
    if not assess:
        assert all(width>y>=0 or y==-100 for *_,width,y in rows)
        return digest
    return dict(manifest=digest,**assess(rows,split))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    path=HERE/'results.json'
    existing=q.load(path) if cli.parse_args().verify else None
    meta=q.load(HERE/'training.json')
    frozen=q.load(HERE/'sealed.json')
    assert frozen['plan']==meta['plan']==PLAN and frozen['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert frozen['previous']==q.sha((PREVIOUS/'results.json').read_bytes())
    digest=check('training',TRAIN,dict(n=meta['roles'],sha256=meta['labels']),existing and existing['training'])
    out=dict(order=list(ARMS),training=digest,sealed=q.sha((HERE/'sealed.json').read_bytes()))
    for split in p.SPLITS:
        out[split]={}
        for name,head,fn in [('branch',BRANCH,branch),('strict',STRICT,strict)]:
            m=check(split+'-'+name,head,frozen[split][name],
                    existing and existing[split][name]['manifest'],split,fn)
            out[split][name]=m
            print(split,name,{k:v['counts'] for k,v in m.items() if isinstance(v,dict) and 'counts' in v},flush=True)
    out['helps_assignment']=all(out[s]['branch']['assignment'][k][1]>0 for s in p.SPLITS
                                for k in ('vs_masked','vs_shifted'))
    out['extension']=all(out[s]['branch']['complete'][k][0]>0 and out[s]['strict']['complete'][k][0]>=0
                         and out[s]['strict']['wrong'][k][0]<=0 for s in p.SPLITS for k in ('vs_masked','vs_parent'))
    if existing:
        assert existing==out
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')
