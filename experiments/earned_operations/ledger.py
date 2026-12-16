"""Compare the sealed menus and actions to the recorded outcomes, publishing numeric decisions."""
import numpy as np
from menus import HERE, STORE, q, pack, VIEWS
from freeze_actions import archive, NAMES
from fit import DESIGN
from hidden import rows_from, publish, PARENT, HEAD

SCALE = 1000000
PREFIX = ('dialogue','turn','due','transaction','goal','new','availability')
ITEMS = ('hidden','visible','move','silent_move','forecast','decision')
HEADER = PREFIX + tuple(name+'_'+key for name in NAMES for key in ITEMS)


def prepared(split,view,info):
    section = info[split][view]
    records,path = archive(split,view,section)
    with np.load(path,allow_pickle=False) as f:
        available = f['features']
        serial = np.maximum.reduceat((available[:,0]*available[:,3]).astype(bool),f['steps'][:-1])
    path = STORE/f'{split}-{view}-frozen.npz'
    assert q.sha(path.read_bytes())==section['predictions']
    with np.load(path,allow_pickle=False) as f:
        return records,serial,f['actions'],f['prior'],f['logp']


def decisions(indices,options,target):
    scores = np.zeros(len(options)+2,np.int32)
    for j,(_,_,ready,tx,_) in enumerate(options,2):
        scores[j] = 1+int(j==target)+2*int(tx) if ready else -1
    codes = scores[indices[:,0]]
    assert codes.min()>=0
    read = indices[:,1]
    assert ((read==0)|((read==indices[:,0])&(codes<3))).all()
    return codes+5*(read>0)


def ledger(split):
    info = q.load(HERE/'frozen.json')
    assert info['design']==DESIGN and info['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert info['order']==list(NAMES)
    original = q.load(PARENT/'results.json')[split]
    parent = iter(rows_from('joint-transition-'+split,original['manifest'],HEAD))
    (h,_,a,prior,logp),(v,serial,b,_,_) = [prepared(split,k,info) for k in VIEWS]
    if split=='soda':
        schema,ds,_ = q.data(split)
    else:
        schema,series = q.source(split)
        ds = dict(series)
    tx = {c.name:c.transactional for c in q.contracts(schema)}
    training = q.load(HERE/'fit.json')['source']['counts']
    prior[:,0,:]=np.log(np.array(training)/sum(training))
    t = 0
    for ordinal,((uid,hidden),(uid2,visible)) in enumerate(zip(h,v,strict=True)):
        assert uid==uid2 and uid in ds
        key = str(ordinal) if split=='soda' else uid
        for j,((_,hs),(move,vs)) in enumerate(zip(hidden,visible,strict=True)):
            ref = next(parent)
            assert (key,j*2)==(ref['dialogue'],ref['turn'])
            obs = ds[uid][2*j+1][1]
            target,shown = pack.label(hs,obs),pack.label(vs,obs)
            assert bool(target)==bool(ref['target'])
            shadow = decisions(a[t],hs,target)
            full = decisions(b[t],vs,shown)
            if j==0:
                assert hs==vs and np.array_equal(shadow,full)
            silent = -1 if ref['opening'] else 0 if serial[t] else move
            moves = [silent,silent]+[1 if z[4] is None else z[4] for z in vs]
            direction = np.array(moves)[b[t,:,0]]
            if ref['opening']:
                direction.fill(-1)
            pre = -prior[t,:,min(2,target)]
            post = -logp[t,:,target]
            assert np.isfinite(post).all()
            values = np.stack((shadow,full,direction,np.full(len(NAMES),silent),
                               np.rint(SCALE*pre),np.rint(SCALE*post)),axis=1).astype(np.int64)
            yield (key,j*2,int(bool(obs)),int(bool(obs) and tx[obs[0]]),ref['goal'],ref['new'],
                   min(2,target),*values.ravel().tolist())
            t+=1
    assert next(parent,None) is None and t==len(a)==len(b)
