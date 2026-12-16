"""Check trajectory consistency and count joint success across all response permutations."""
import argparse
from itertools import groupby
import json
from math import factorial
import numpy as np

from assess import contrast
from score_changes import rows_from,publish
from replay_pending import ARMS,PLAN,HERE,STORE,SPLITS,BRANCH,STRICT,r,q,combined

LABELS=('dialogue','simulated','sequence','width','remainder')


def paired(values):
    x=np.asarray(values,int)
    return dict(counts=x.sum(0).tolist(),against_parent=contrast(x[:,3]-x[:,0]),
                against_current=contrast(x[:,3]-x[:,2]),against_rule=contrast(x[:,3]-x[:,1]))


def strict(split,rows):
    old=combined.original(split)
    assert [r[0] for r in rows]==[v['dialogue'] for v in old]
    arr=np.array([v[1:] for v in rows],int).reshape(len(rows),len(ARMS),2)
    released,end=arr.transpose(2,0,1)
    assert np.array_equal(arr[:,0],[[v['coordinates_obtained'],v['coordinates_end']] for v in old])
    assert np.all((released>0)==(released[:,:1]>0))
    assert np.all(released<=np.array([v['plain'] for v in old])[:,None])
    assert np.isin(end,[r.CORRECT,r.WRONG,r.DIFFERENT,r.STOP]).all()
    done=end==r.CORRECT
    depth=np.array([v['depth'] for v in old])
    unseen=np.array([v['new'] for v in old],bool)
    assert np.all(done<=(released==depth[:,None]))
    return dict(n=len(old),correct=paired(done),wrong=paired(end==r.WRONG),stop=paired(end==r.STOP),
                unsupported=paired(end==r.DIFFERENT),multiple=paired(done&(released>1)),
                unseen=paired(done&unseen[:,None]),lost=paired(~done&done[:,:1]),
                gained=paired(done&~done[:,:1]))


def branch(split,rows):
    meta=q.load(r.HERE/'combined.json')[split]
    ref=rows_from('combined-replies-'+split,meta['manifest'],combined.HEADER)
    index={v['dialogue']:v for v in ref}
    data=[]
    final_read=dict(every=0,some=0,none=0)
    for uid,g in groupby(rows,key=lambda x:x[0]):
        raw=np.array([row[1:] for row in g],int)
        order,size,new,opening,terminal,legal=raw[:,:6].T
        n=size[0]
        assert n in (2,3) and np.array_equal(order,np.arange(factorial(n)))
        assert all((a==a[0]).all() for a in (size,new,opening))
        assert index[uid]['eligible'] and opening[0]==index[uid]['all_coordinates']
        matched,end,over,full=raw[:,6:].reshape(len(order),len(ARMS),4).transpose(2,0,1)
        assert (full==full[:1]).all()
        assert np.isin(end,[r.CORRECT,r.WRONG,r.DIFFERENT,r.STOP]).all()
        assert ((matched>=0)&(matched<n)).all()
        assert np.all((end==r.CORRECT)<=(matched==n-1)) and np.all(over<=(end==r.DIFFERENT))
        assert np.all((end==r.CORRECT)<=terminal[:,None])
        assert np.all((matched==n-1)<=legal[:,None])
        if opening[0]:
            final_read['every' if terminal.all() else 'some' if terminal.any() else 'none']+=1
        data.append((uid,opening[0],n,new[0],terminal.all(),legal.all(),
                     (end==r.CORRECT).all(0),(matched==n-1).all(0),
                     (end==r.WRONG).any(0),over.any(0),full[0]))
    assert len(data)==len({v[0] for v in data})==q.load(HERE/'availability.json')[split]['counts']['joint']
    active,n,new,terminal,legal,done,asked,wrong,over,full=[np.array(t)[:,None] if i<5 else np.array(t)
            for i,t in enumerate(list(zip(*data))[1:])]
    fixed=active.astype(bool)
    assert int(active.sum())==meta['coordinates']['supported']
    assert int((full[:,:1]&fixed).sum())==meta['coordinates']['both']
    return dict(n=len(data),replays=len(rows),opened=int(active.sum()),
                every_order=final_read['every'],order_sensitive=final_read['some'],never=final_read['none'],
                unseen=int(new.sum()),opened_unseen=int((active&new).sum()),three=int((n==3).sum()),
                opened_three=int((fixed&(n==3)).sum()),menu=int((fixed&legal).sum()),
                supplied_calls=int(terminal.sum()),read_bound=int((fixed&terminal&legal).sum()),
                complete=paired(done&fixed),followups=paired(asked&fixed),
                unseen_complete=paired(done&fixed&new),three_complete=paired(done&fixed&(n==3)),
                wrong=paired(wrong&fixed),redundant=paired(over&fixed),
                with_opening=paired(done),followups_with_opening=paired(asked),
                complete_answer=paired(full&fixed))


def readback(name,columns,record,source,verify,only_stop=False):
    filename=name+'.json'
    if only_stop:
        name+='-stop'
    if verify:
        digest=source
    else:
        raw=((STORE/'abstention' if only_stop else STORE)/filename).read_bytes()
        assert q.sha(raw)==record['sha256']
        rows=json.loads(raw)
        if columns!=LABELS:
            (branch if columns==BRANCH else strict)(name.split('-')[0],rows)
        digest=publish('toolVSS/partial-answers-'+name+'-v1',columns,rows)
    values=rows_from('partial-answers-'+name,digest,columns)
    rows=[[v[k] for k in columns] for v in values]
    assert len(rows)==record['n']
    assert q.sha(json.dumps(rows,separators=(',',':')).encode())==record['sha256']
    return digest,rows


def report(verify,only_stop=False):
    log=HERE/('sealed-stop.json' if only_stop else 'sealed.json')
    sealed=q.load(log)
    if only_stop:
        assert sealed['exploratory']==q.sha((HERE/'abstention.md').read_bytes())
    assert sealed['plan']==PLAN and sealed['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert sealed['columns']==dict(branch=list(BRANCH),strict=list(STRICT))
    assert sealed['previous']==q.sha((r.HERE/'results.json').read_bytes())
    meta=q.load(HERE/'training.json')
    path=HERE/('results-stop.json' if only_stop else 'results.json')
    expected=q.load(path) if verify else None
    record=dict(n=meta['messages'],sha256=meta['labels'])
    digest,labels=readback('training',LABELS,record,expected['training'] if verify else None,verify)
    assert sum(y>0 for *_,y in labels)==meta['followups']
    assert all(0<=y<(1<<n)-1 and (sim or not y) for uid,sim,_,n,y in labels)
    out=dict(order=list(ARMS),sealed=q.sha(log.read_bytes()),training=digest)
    for split in SPLITS:
        out[split]={}
        for mode,keys,func in [('branch',BRANCH,branch),('strict',STRICT,strict)]:
            digest,rows=readback(split+'-'+mode,keys,sealed[split][mode],
                                 expected[split][mode]['manifest'] if verify else None,verify,only_stop)
            if only_stop:
                primary=q.load(HERE/'results.json')[split][mode]
                old=rows_from('partial-answers-'+split+'-'+mode,primary['manifest'],keys)
                for before,after in zip(old,rows,strict=True):
                    values=dict(zip(keys,after,strict=True))
                    assert all(values[k]==before[k] for k in keys if k.startswith('parent_') or k=='dialogue')
                    if mode=='strict' and before['parent_end']!=r.STOP:
                        for m in ARMS[1:]:
                            assert (values[m+'_steps'],values[m+'_end'])==(before['parent_steps'],before['parent_end'])
                    if mode=='branch' and before['parent_full']:
                        assert all(values[m+'_full'] for m in ARMS)

            result=func(split,rows)
            out[split][mode]=dict(manifest=digest,**result)
            print(split,mode,{k:v['counts'] if isinstance(v,dict) else v for k,v in result.items()},flush=True)
    out['adaptation']=all(out[k]['branch']['complete']['against_parent'][1]>0 for k in SPLITS)
    out['change']=all(out[k]['branch']['complete']['against_current'][1]>0 for k in SPLITS)
    out['history_safe']=all(out[k]['strict']['correct']['against_parent'][0]>=0 and
                            out[k]['strict']['wrong']['against_parent'][0]<=0 for k in SPLITS)
    if verify:
        assert out==expected
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    cli.add_argument('--only-stop',action='store_true')
    args=cli.parse_args()
    report(args.verify,args.only_stop)
