"""Join future measurements only after proposals for every service removal are frozen."""
import argparse
import json
import numpy as np

from acquisition import HELD,corpus,Catalog,load,sha
from parents import HERE,PLAN,OUT,PRIOR
from score_disclosure import HEAD as PREV,primary,rows_from,stats,publish

ARMS = ('all','product','learned')
OPTIONS = ('live','blocked','irrelevant')
HEAD = tuple('dialogue turn primary call unseen goal old new disabled control'.split())+tuple(
    f'{opt}_{name}' for opt in OPTIONS for name in ('method','role','product','value'))


def create(split):
    meta = load(HERE/(split+'.json'))
    path = OUT/(split+'-scores.npz')
    with np.load(path,allow_pickle=False) as pack:
        x = {k:v for k,v in pack.items()}
    lib = Catalog(corpus(split)[0])
    services = meta['services']
    data = []
    digest = load(PRIOR/'results.json')['results'][split]['manifest']
    previous = rows_from('next-disclosure-'+split,digest,PREV)
    assert len(previous)==meta['n']
    if split!='soda':
        assert sha(json.dumps([(r['dialogue'],r['turn']) for r in previous]).encode())==meta['keys']
    for i,p in enumerate(previous):
        n = p['dialogue']
        target = p['method']
        assert x['method'][i,0]==p['direction'] and x['role'][i,0]==p['prefix']
        disabled = control = 0
        if split!='soda':
            disabled = 1+services.index(lib.methods[target].service)
            others = [j+1 for j in range(len(services)) if j+1!=disabled]
            control = others[int(sha(n.encode()),16)%len(others)]
        r = dict(dialogue=n,turn=p['turn'],primary=int(primary(p)),call=p['call'],unseen=p['unseen'],
                 goal=target,old=p['old'],new=p['new'],disabled=disabled,control=control)
        for option,j in zip(OPTIONS,(0,disabled,control),strict=True):
            for k in ('method','role','product','value'):
                value = x[k][i,j]
                r[option+'_'+k] = int(value.view(np.uint32) if k in ('product','value') else value)
            if j and x['method'][i,j]>=0:
                assert lib.methods[x['method'][i,j]].service!=services[j-1]
        data.append(r)
    return data


def columns(data,opt):
    def col(k):
        return np.array([r[opt+'_'+k] for r in data])
    values = np.column_stack([col(k).astype(np.uint32).view(np.float32) for k in ('product','value')])
    role = col('role')
    available = role>=0
    accept = np.column_stack((available,available[:,None] & (values>=.5)))
    return col('method'),role,values,accept


def fixed(data,social):
    names = np.array([r['dialogue'] for r in data])
    all_ = np.ones(len(data),bool)
    method,role,_,ask = columns(data,'live')
    if social:
        return stats(names,{'exposure':(all_,ask[:,:,None])},ARMS,((2,1),(2,0)))
    goal,new,old = [np.array([r[k] for r in data]) for k in ('goal','new','old')]
    active,call,unseen = [np.array([bool(r[k]) for r in data]) for k in ('primary','call','unseen')]
    right = method==goal
    literal = (right & ((new & (1<<role.clip(min=0)))>0))[:,None] & ask
    repeat = (right & ((old & (1<<role.clip(min=0)))>0))[:,None] & ask
    assert not literal[~active].any()
    _,_,_,blocked = columns(data,'blocked')
    other,coord,_,permitted = columns(data,'irrelevant')
    invariant = ((method==other) & (role==coord))[:,None] & permitted
    masks = dict(hits=(active,literal),lost=(active,literal[:,0,None]&~literal),
                 joint=(active,literal&~blocked),unchanged_hits=(active,literal&invariant),
                 disrupted=(active,literal&~invariant),unseen=(active&unseen,literal),
                 questions=(all_,ask),off_target=(~call,~right[:,None]&ask),
                 repeats=(~call,repeat),at_call=(call,ask),blocked=(all_,blocked),
                 blocked_pre=(~call,blocked),irrelevant=(all_,permitted))
    return stats(names,{k:(s,v[:,:,None]) for k,(s,v) in masks.items()},ARMS,((2,1),(2,0)))


def ranking(data,together):
    # One score per available question. Matched quotas and boundary ties are
    # recomputed inside each whole-dialogue draw, across both availability states.
    nums = [columns(data,opt) for opt in (('live','blocked') if together else ('live',))]
    ids = np.unique([r['dialogue'] for r in data],return_inverse=True)[1]
    count = ids.max()+1
    who = np.concatenate([ids[role>=0] for _,role,_,_ in nums])
    score = np.vstack([v[role>=0] for _,role,v,_ in nums])
    m,r,_,_ = nums[0]
    hit = np.array([row['primary'] and a==row['goal'] and (row['new'] & (1<<max(b,0)))>0
                    for a,b,row in zip(m,r,data,strict=True)],bool)[r>=0]
    y = np.zeros(len(who),np.int32)
    y[:len(hit)] = hit
    fractions = np.array([.25,.50,.75])
    order = []
    for column in score.T:
        ix = np.argsort(-column)
        starts = np.r_[0,np.flatnonzero(np.diff(column[ix]))+1]
        order.append((who[ix],y[ix],starts))

    def precision(weights):
        result = []
        for people,positive,groups in order:
            cells = weights[:,people]
            n = np.add.reduceat(cells,groups,axis=1,dtype=np.int32).cumsum(1,dtype=np.int32)
            h = np.add.reduceat(cells*positive,groups,axis=1,dtype=np.int32).cumsum(1,dtype=np.int32)
            budget = n[:,-1,None]*fractions
            at = np.array([np.searchsorted(v,q) for v,q in zip(n,budget,strict=True)])
            rows = np.arange(len(weights))[:,None]
            past = np.where(at==0,0,n[rows,at-1])
            correct = np.where(at==0,0,h[rows,at-1])
            boundary = (budget-past)/(n[rows,at]-past)
            result.append((correct+boundary*(h[rows,at]-correct))/budget)
        return np.stack(result,axis=-1)

    means = precision(np.ones((1,count),np.int32))[0]
    rng = np.random.default_rng(8417)
    changes = []
    for _ in range(100):
        weights = np.array([np.bincount(a,minlength=count) for a in rng.integers(count,size=(100,count))],np.int32)
        p = precision(weights)
        changes.append(p[:,:,1]-p[:,:,0])
    intervals = np.quantile(np.vstack(changes),[.025,.975],axis=0)
    result = dict(candidates=len(y),hits=int(y.sum()))
    for j,label in enumerate(('quarter','half','three_quarters')):
        a,b = means[j]
        result[label] = np.round(100*np.array([a,b,b-a,*intervals[:,j]]),4).tolist()
    return result


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    path = HERE/'results.json'
    fit = load(HERE/'fit.json')
    assert fit['protocol']==PLAN
    if not verify:
        for s in HELD:
            assert fit['held'][s]['sha256']==sha((OUT/(s+'-scores.npz')).read_bytes())
    report = dict(arms=list(ARMS),protocol=PLAN,results={})
    for s in HELD:
        domain = 'question-value-'+s
        if verify:
            digest = load(path)['results'][s]['manifest']
            rows = rows_from(domain,digest,HEAD)
        else:
            rows = create(s)
            digest = publish('toolVSS/'+domain+'-v1',HEAD,[tuple(r[k] for k in HEAD) for r in rows])
            assert rows_from(domain,digest,HEAD)==rows
        result = fixed(rows,s=='soda')
        print(s,result.get('hits',result.get('exposure')),result.get('joint'),result.get('blocked'),flush=True)
        if s!='soda':
            for key in ('paired','live'):
                result[key] = ranking(rows,key=='paired')
                print(s,key,result[key],flush=True)
        result['manifest'] = digest
        report['results'][s] = result
    if verify:
        assert load(path)==report
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
