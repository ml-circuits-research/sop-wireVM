"""Paired dialogue counts. Separately score the forecast and the benefit of a second look."""
import argparse
import json
import numpy as np
from teach import credit,ARMS
from collect import q,load,HERE,STORAGE,PROTOCOL
from freeze import cached,SPLITS
from hidden import rows_from,publish,HEAD,PARENT

NAMES=('direct',*ARMS)
BASE=('dialogue','turns','witnesses','new','reachable','strict_reachable','max_depth')
PER=('outcome','transaction','asked','ordered','first_event','first_probability')
SECOND=('remaining','different','static','updated','static_path','updated_path')
HEADER=BASE+tuple(k+'_'+v for k in NAMES for v in PER)+SECOND
TRAIN=('dialogue','state','parent','from_action','depth','choices','immediate_mask','path_mask','event')
EFFECT=('dialogue','state','action','changed','immediate','path')
SCALE=1000000


def training():
    _,episodes=load('train')
    for uid,_,_,nodes in episodes:
        parents={0:(-1,-1,-1)}
        for i,((order,_,choices),labels) in enumerate(zip(nodes,credit(nodes),strict=True)):
            for j,(*_,child,event) in enumerate(choices):
                if child>=0:
                    assert child not in parents
                    parents[child]=i,j,event
            prev,action,event=parents[i]
            yield (uid,i,prev,action,len(order),len(choices),
                   *(sum(1<<j for j in a) for a in labels),event)


def prob(x):
    return round(SCALE*float(x))


def output(nodes,mat,arm):
    i=0
    path=[]
    event=forecast=-1
    while True:
        order,prior,actions=nodes[i]
        j=prior if arm<0 else int(mat[i][:,arm,0].argmax())
        path.append(j)
        _,role,tx,ok,child,flag=actions[j]
        if child<0:
            outcome=0 if not j else 1 if role else 2 if not ok else 3
            return (outcome,tx,len(order)+int(outcome==1),int(order==list(range(2,2*len(order)+1,2))),
                    event,forecast), [path,order,ok]
        if not i:
            event,forecast=flag,prob(mat[i][j,arm,1])
        i=child


def second(nodes,mat,trace,labels):
    path=trace[0]
    if len(path)<2:
        return (-1,)*6
    first=nodes[0][2][path[0]]
    child=first[4]
    choices=nodes[child][2]
    actual=choices[path[1]]
    if not actual[1] or actual[0]!=first[0]:
        return (-1,)*6
    old={a[1]:mat[0][j,1,0] for j,a in enumerate(nodes[0][2])
         if a[0]==first[0] and a[1] and a[1]!=first[1]}
    options=[a for a in choices if a[0]==first[0] and a[1] in old]
    if len(options)<2:
        return (-1,)*6
    earlier=max(options,key=lambda a:old[a[1]])
    def win(a):
        return int(a[4]>=0 and 0 not in labels[a[4]][1])
    return (int(any(a[4]>=0 for a in choices)),int(earlier!=actual),
            int(earlier[4]>=0),int(actual[4]>=0),win(earlier),win(actual))


def gather(split):
    _,groups=load(split)
    values=cached(split)
    replay=(STORAGE/(split+'-live.json')).read_bytes()
    assert q.sha(replay)==q.load(HERE/'replay.json')[split]['sha256']
    openings={r['dialogue']:r for r in rows_from('joint-transition-'+split,
              q.load(PARENT/'results.json')[split]['manifest'],HEAD) if r['turn']==0}
    k=0
    rows,events=[],[]
    for (uid,end,n,nodes),online in zip(groups,json.loads(replay),strict=True):
        labels=credit(nodes)
        mat=[]
        strict=False
        for i,(order,_,steps) in enumerate(nodes):
            if order==list(range(2,2*end+1,2)) and any(a[3] for a in steps):
                strict=True
            mat.append(values[k:k+len(steps)])
            for j,step in enumerate(steps):
                if step[4]>=0:
                    events.append((uid,i,j,step[5],*(prob(x) for x in mat[-1][j,:,1])))
            k+=len(steps)
        results=[output(nodes,mat,arm) for arm in (-1,0,1)]
        assert [trace for _,trace in results]==online, (uid,online,results)
        old=openings[uid]
        assert (old['scores_index']>=2)==(results[0][0][0]>=2)
        assert (old['scores_index']>=2 and old['target']==old['scores_index'])==(end==0 and results[0][0][0]==3)
        control=second(nodes,mat,online[2],labels)
        rows.append((uid,end,n,old['new'],int(0 not in labels[0][1]),int(strict),
                     max(len(a[0]) for a in nodes),*(x for arm,_ in results for x in arm),*control))
    assert k==len(values) and len(rows)==len(openings)
    return rows,events


def paired(d):
    d=np.array(d,int)
    if not len(d):
        return None
    gain,loss=int((d>0).sum()),int((d<0).sum())
    counts=np.array([gain,loss,len(d)-gain-loss])
    # One difference per independent dialogue. Multinomial is exact resampling of its histogram.
    draws=np.random.default_rng(731).multinomial(len(d),counts/len(d),size=10000)
    lo,hi=np.percentile(draws[:,0]-draws[:,1],[2.5,97.5])
    return dict(n=len(d),won=gain,lost=loss,pp=[round(x*100/len(d),4) for x in (gain-loss,lo,hi)])


def loss(p,y):
    if not len(y):
        return None
    p=np.clip(p,1.e-7,1-1.e-7)
    return round(float(-np.mean(np.log(np.where(y==1,p,1-p)))),6)


def summary(rows,events):
    def col(k):
        return np.array([a[k] for a in rows],int)
    total=len(rows)
    assert len({r['dialogue'] for r in rows})==total
    n=col('turns')
    seen=col('new')==1
    constant=q.load(HERE/'fit.json')['constant']
    result=dict(dialogues=total,new=int(seen.sum()),reachable=int(col('reachable').sum()),
                strict_reachable=int(col('strict_reachable').sum()),
                with_followup=int((n>0).sum()),has_reply=int((col('witnesses')>0).sum()),
                with_two_replies=int((col('witnesses')>=2).sum()),
                can_take_two=int((col('max_depth')>=2).sum()))
    def counts(**kw):
        return {k:int(v.sum()) for k,v in kw.items()}
    outputs=[]
    for name in NAMES:
        def field(k):
            return col(name+'_'+k)
        code,asked=field('outcome'),field('asked')
        exact=code==3
        strict=exact & (field('ordered')==1) & (asked==n)
        assert np.all(exact<=col('reachable')) and np.all(strict<=col('strict_reachable'))
        metrics=dict(exact=exact,strict=strict,unseen=exact & seen,immediate=exact&(asked==0),
                     after_question=exact&(asked>0),after_two=exact&(asked>=2),wrong=code==2,
                     wrong_transaction=(code==2)&(field('transaction')==1),blocked=code==1,
                     abstain=code==0,interrupted=asked>0,second=asked>=2)
        outputs.append(metrics)
        result[name]=dict(counts(**metrics),requests=int(asked.sum()))
    result['delta']={k:paired(outputs[2][k].astype(int)-outputs[1][k].astype(int)) for k in outputs[1]}
    if not events:
        return result
    y=np.array([a['changed'] for a in events])
    result['forecast']=dict(edges=len(y),changed=int(y.sum()),constant=loss(constant,y),
        **{k:loss(np.array([r[k] for r in events])/SCALE,y) for k in ARMS})
    reached=col('path_first_event')>=0
    p=col('path_first_probability')/SCALE
    y=col('path_first_event')
    result['first']=dict(n=int(reached.sum()),constant=loss(constant,y[reached]),path=loss(p[reached],y[reached]))
    surprising=np.where(y==1,p,1-p)<.5
    second={}
    for k,which in [('all',reached),('unexpected',surprising),('expected',~surprising)]:
        m=(col('remaining')>=0)&which
        assert np.all(reached[m])
        stats=counts(**{c:col(c)[m] for c in SECOND})
        second[k]=dict(stats,n=int(m.sum()),effect=paired((col('updated')-col('static'))[m]),
                       onward=paired((col('updated_path')-col('static_path'))[m]))
    result['second_look']=second
    return result


def ledger(name,header,raw,digest=None):
    if digest is None:
        digest=publish('toolVSS/'+name+'-v1',header,raw)
    rows=rows_from(name,digest,header)
    if raw is not None:
        assert raw==[tuple(r[k] for k in header) for r in rows]
    return rows,digest


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    cli.add_argument('--preview',action='store_true')
    args=cli.parse_args()
    path=HERE/'results.json'
    past=q.load(path) if args.verify else {}
    result=dict(protocol=PROTOCOL,frozen=q.sha((HERE/'frozen.json').read_bytes()),
                replay=q.sha((HERE/'replay.json').read_bytes()))
    if not args.preview:
        data,manifest=ledger('local-requests-train',TRAIN,None if args.verify else list(training()),past.get('training'))
        result['training']=manifest
        fit=q.load(HERE/'fit.json')
        assert len(data)==fit['positions'] and sum(a['immediate_mask']!=a['path_mask'] for a in data)==fit['different']
        assert sum(a['event']>=0 for a in data)==fit['supported'] and sum(a['event']==1 for a in data)==fit['changes']
    for split in SPLITS:
        decisions,events=(None,None) if args.verify else gather(split)
        refs={}
        if args.preview:
            rows=[dict(zip(HEADER,r,strict=True)) for r in decisions]
            edges=[dict(zip(EFFECT,r,strict=True)) for r in events]
        else:
            old=past.get(split,{}).get('manifests',{})
            rows,refs['paths']=ledger('local-requests-'+split,HEADER,decisions,old.get('paths'))
            edges=[]
            if split!='soda':
                edges,refs['events']=ledger('local-effects-'+split,EFFECT,events,old.get('events'))
        r=summary(rows,edges)
        result[split]=dict(r,manifests=refs)
        print(split,r['path'],r['immediate'],r.get('forecast'),flush=True)
    if args.verify:
        assert result==past
    else:
        (STORAGE/'preview.json' if args.preview else path).write_text(json.dumps(result,indent=2)+'\n')
