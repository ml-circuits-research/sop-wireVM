"""Compare the same two local positions even when the learned policy stops early."""
import argparse
from collections import Counter,defaultdict
import json
import numpy as np
from measure import ARMS, PROTOCOL, HERE, STORAGE, SCALE, q, load, cached, paired, credit, ledger, prob

COLUMNS=('dialogue','action','total','options','available','eligible','opportunities','selected','changed')
METRICS=('forecast','different','static','updated','static_path','updated_path')
HEADER=COLUMNS+tuple(a+'_'+k for a in ARMS for k in METRICS)


def priority(uid,j):
    return q.sha(f'{uid}/{j}'.encode())


def gather(split):
    _,groups=load(split)
    values=cached(split)
    offset=0
    for uid,_,_,nodes in groups:
        credits=credit(nodes)
        mat=[]
        for _,_,steps in nodes:
            mat.append(values[offset:offset+len(steps)])
            offset+=len(steps)
        opening=nodes[0][2]
        edges=[]
        qualified=[]
        possible=[]
        for j,(method,role,_,_,child,event) in enumerate(opening):
            if child<0:
                continue
            after=nodes[child][2]
            before={a[1]:i for i,a in enumerate(opening) if a[0]==method and a[1] and a[1]!=role}
            options={a[1]:i for i,a in enumerate(after) if a[0]==method and a[1] in before}
            available=sum(after[i][4]>=0 for i in options.values())
            stats=[]
            if len(options)>=2:
                qualified.append(j)
                if available:
                    possible.append(j)
                for arm in range(len(ARMS)):
                    old=max(options,key=lambda r:mat[0][before[r],arm,0])
                    fresh=max(options,key=lambda r:mat[child][options[r],arm,0])
                    a,b=[after[options[r]][4] for r in (old,fresh)]
                    def viable(index):
                        return int(index>=0 and 0 not in credits[index][1])
                    stats.extend([prob(mat[0][j,arm,1]),int(old!=fresh),int(a>=0),int(b>=0),viable(a),viable(b)])
            else:
                stats=[-1]*(2*len(METRICS))
            edges.append((j,len(options),available,event,stats))
        chosen=min(possible,key=lambda j:priority(uid,j),default=-1)
        for j,count,left,event,stats in edges:
            yield uid,j,len(edges),count,left,len(qualified),len(possible),int(chosen==j),event,*stats
    assert offset==len(values)


def contrast(delta,flag):
    rng=np.random.default_rng(731)
    grouped=[]
    for mask in (flag,~flag):
        x=delta[mask]
        if not len(x):
            return None
        p=np.bincount(x+1,minlength=3)/len(x)
        counts=rng.multinomial(len(x),p,size=10000)
        grouped.append((counts[:,2]-counts[:,0])/len(x))
    effect=delta[flag].mean()-delta[~flag].mean()
    return [round(float(100*v),4) for v in (effect,*np.percentile(grouped[0]-grouped[1],[2.5,97.5]))]


def summary(rows):
    by_id=defaultdict(list)
    for r in rows:
        by_id[r['dialogue']].append(r)
    for uid,group in by_id.items():
        choices=[r for r in group if r['options']>=2 and r['available']]
        pick=min((r['action'] for r in choices),key=lambda j:priority(uid,j),default=-1)
        assert all(r['selected']==(r['action']==pick) and r['total']==len(group)
                   and r['opportunities']==len(choices) for r in group)
    chosen=[r for r in rows if r['selected']]
    result=dict(exposures=len(rows),with_coverage=sum(r['options']>=2 for r in rows),
                possible=sum(r['options']>=2 and r['available']>0 for r in rows),
                dialogues=len(by_id),sample=len(chosen))
    for name in ARMS:
        def v(label):
            return np.array([r[name+'_'+label] for r in chosen])
        p=v('forecast')/SCALE
        flag=np.where([r['changed'] for r in chosen],p,1-p)<.5
        delta=v('updated')-v('static')
        out=dict(extra_benefit=contrast(delta,flag),
                 selective=int(np.where(flag,v('updated'),v('static')).sum()))
        for label,mask in [('all',np.ones(len(chosen),bool)),('unexpected',flag),('expected',~flag)]:
            out[label]=dict(n=int(mask.sum()),effect=paired(delta[mask]),
                            onward=paired((v('updated_path')-v('static_path'))[mask]),
                            **{k:int(v(k)[mask].sum()) for k in METRICS[1:]})
        result[name]=out
    return result


def training_counts(rows):
    count=Counter()
    for row in rows:
        a,b=row['immediate_mask'],row['path_mask']
        assert a and b
        if a!=b:
            assert a!=1 and (b==1 or b&a==b)
            count['abstain' if b==1 else 'narrow']+=1
    return count


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    verify=parser.parse_args().verify
    book=HERE/'attention.json'
    past=q.load(book) if verify else {}
    from measure import TRAIN
    train,_=ledger('local-requests-train',TRAIN,None,q.load(HERE/'results.json')['training'])
    report=dict(protocol=q.sha((HERE/'attention.md').read_bytes()),parent=q.sha((HERE/'results.json').read_bytes()),
                training=training_counts(train))
    for split in ('dev','test'):
        data=None if verify else list(gather(split))
        rows,manifest=ledger('local-replanning-'+split,HEADER,data,past.get(split,{}).get('manifest'))
        report[split]=dict(summary(rows),manifest=manifest)
        for name in ARMS:
            k=report[split][name]
            print(split,name,len(rows),k['all'],k['selective'],k['extra_benefit'],k['unexpected']['n'])
    if verify:
        assert report==past
    else:
        book.write_text(json.dumps(report,indent=2)+'\n')
