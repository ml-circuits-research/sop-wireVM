"""Join predictions to recorded calls and evaluate each branch to first divergence."""
import argparse
import json
import numpy as np

from learn_choices import HERE,STORE,DESIGN,q,NAMES,GROUPS,MODES,SEEDS
from score_changes import load_sealed,ITEMS,PREFIX,rows_from,publish,report
from held_choices import REL,ORDER,VIEWS,pack
from ceiling import PARENT

KEYS = ('dialogue','turn')
MODELS = NAMES[1:]
COLUMNS = ITEMS+('assignment','destination')
REFERENCES = ('previous',ORDER[REL])
HEADER = KEYS+tuple(n+'_'+k for n in MODELS for k in COLUMNS)+tuple(n+'_destination' for n in REFERENCES)
BASE = PREFIX+tuple(n+'_'+k for n in REFERENCES for k in ITEMS)
PAIRINGS = ((1,0),(2,0),(2,1),(1,3),(2,3))


def saved(split,view):
    info=q.load(HERE/'frozen.json')
    assert info['protocol']==DESIGN and info['order']==list(MODELS)
    for field in ('fit','held'):
        assert info[field]==q.sha((HERE/(field+'.json')).read_bytes())
    cfg=info[split][view]
    data=STORE/cfg['file']
    assert cfg['sha256']==q.sha(data.read_bytes())
    with np.load(data,allow_pickle=False) as z:
        return z['actions'],z['silent']


def concrete(menu,index):
    if index<2:
        return None
    method,variant=divmod(index-2,2)
    name,tx,direction,entries=menu[method]
    args=entries[0 if variant else REL]
    assert args is not None and (not variant or args!=entries[REL])
    return (tuple(name),args),tx,1 if direction is None else direction,variant+1


def outcome(menu,indices,target):
    chosen,priced = indices.tolist()
    assert not priced or priced==chosen>=2
    action=concrete(menu,chosen)
    if action is None:
        return 0,None,0,0
    call,tx,direction,variant=action
    assert not (tx and priced)
    same=int(bool(target) and call[0]==target[0])
    correct=int(bool(target) and call==target[:2])
    return 1+correct+2*int(tx)+5*int(bool(priced)),direction,variant,same


def ledger(split):
    data = q.load(PARENT/'frozen.json')
    panels = [load_sealed(data,split,v) for v in VIEWS]
    (a,_),(b,silent) = [saved(split,v) for v in VIEWS]
    corpus = dict(q.source(split)[1]) if split!='soda' else {}
    t=0
    for ordinal,((uid,h),(other,v)) in enumerate(zip(*panels,strict=True)):
        assert uid==other
        key = str(ordinal) if split=='soda' else uid
        opening=True
        for j,(blind,full) in enumerate(zip(h,v,strict=True)):
            target = corpus[uid][2*j+1][1] if corpus else None
            values = []
            for k in range(len(MODELS)):
                x = outcome(blind[0],a[t,k],target)
                y = outcome(full[0],b[t,k],target)
                if not j:
                    assert x==y
                mode=k//len(SEEDS)
                assert mode==1 or (x[2]!=2 and y[2]!=2)
                idle=-1 if opening else int(silent[t,mode])
                move=idle if opening or y[1] is None else y[1]
                values.extend((x[0],y[0],move,idle,x[2],x[3]))
            for reference in (0,REL):
                idx=blind[1][reference][0]
                values.append(int(bool(target) and idx>=2 and tuple(blind[0][idx-2][0])==target[0]))
            yield (key,2*j,*values)
            opening=opening and not target
            t+=1
    assert t==len(a)==len(b)


def breakdown(rows,inputs):
    ids=np.array([row[0] for row in rows])
    starts=np.r_[0,np.flatnonzero(ids[1:]!=ids[:-1])+1]
    group=np.cumsum(np.isin(np.arange(len(ids)),starts))-1
    due=np.array([row[2] for row in rows],bool)[:,None]
    names=(*NAMES,REFERENCES[1])
    hidden=np.array([r[len(PREFIX)::len(ITEMS)] for r in rows])
    same=np.array([[r[n+'_destination'] for n in names] for r in inputs])
    version=np.array([[r[n+'_assignment'] for n in MODELS] for r in inputs])
    assert hidden.shape==same.shape
    result={}
    for policy in ('all','read'):
        codes=hidden%5 if policy=='all' else np.where(hidden>=5,hidden-5,0)
        good=(codes==2)|(codes==4)
        error=~np.where(due,good,codes==0)
        prior=error.cumsum(0)-error
        live=prior==prior[starts][group]
        wrong=live&((codes==1)|(codes==3))
        miss=live&error&(codes==0)
        stop=wrong&~due
        method=wrong&due&(same==0)
        args=wrong&due&(same==1)
        assert np.array_equal(stop|method|args,wrong)
        stats=dict(early=stop,method=method,arguments=args,omitted=miss)
        result[policy]={k:[round(float(x[:,g].sum(0).mean()),4) for g in (*GROUPS,[len(NAMES)])]
                        for k,x in stats.items()}
        old=np.pad(version,((0,0),(1,1)))==2
        result[policy].update(original_correct=round(float((live&good&old).sum()/len(SEEDS)),4),
                              original_error=round(float((wrong&old).sum()/len(SEEDS)),4))
    return result


def measure(split,items):
    manifest=q.load(PARENT/'results.json')[split]['manifest']
    prior=rows_from('operation-changes-'+split,manifest,BASE)
    rows=[]
    for a,b in zip(prior,items,strict=True):
        assert all(a[k]==b[k] for k in KEYS)
        rows.append(tuple(a[k] for k in PREFIX)+tuple(source[name+'_'+k] for name,source in
                    [(NAMES[0],a),*((n,b) for n in MODELS),(REFERENCES[1],a)] for k in ITEMS))
    result=report(split,rows,names=(*NAMES,REFERENCES[1]),groups=(*GROUPS,[len(NAMES)]),
                  modes=('previous',*MODES,'fixed'),online=True,unrestricted=True,pairs=PAIRINGS)
    result['source']=manifest
    if split!='soda':
        result['breakdown']=breakdown(rows,items)
        for rule in ('read','all'):
            totals = result[rule]['mean']
            for i in range(4):
                assert abs(sum(result['breakdown'][rule][k][i] for k in ('early','method','arguments'))
                           -totals['hidden_wrong'][i])<.0003
        delta=result['read']['change']['both_vs_previous']
        result['passed']=bool(delta['hidden'][0]>0 and delta['balance'][0]>0 and delta['hidden_tx'][0]<=0)
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args=cli.parse_args()
    path=HERE/'results.json'
    info=dict(protocol=DESIGN,order=('previous',*MODES,'fixed'),seeds=SEEDS,
              frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in pack.SPLITS:
        key='alternative-paths-'+split
        if args.verify:
            digest=q.load(path)[split]['manifest']
        else:
            packed=list(ledger(split))
            measure(split,[dict(zip(HEADER,r,strict=True)) for r in packed])
            digest=publish('toolVSS/'+key+'-v1',HEADER,packed)
        loaded=rows_from(key,digest,HEADER)
        info[split]=dict(measure(split,loaded),manifest=digest)
        for rule in ('read','all'):
            print(split,rule,info[split][rule]['mean'],flush=True)
    info['keep']=all(info[s]['passed'] for s in ('dev','test'))
    if args.verify:
        assert q.load(path)==json.loads(json.dumps(info))
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
