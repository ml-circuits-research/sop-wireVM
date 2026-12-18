"""Exact typed inputs, taking account of all decisions up to the current choose."""
from collections import Counter
from pathlib import Path
import hashlib,json,os,struct
import numpy as np
from recipes import DEST,batches

HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['R'])
OUT=ROOT/'observations'
FOLDER=DEST/'typed'

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def save(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=int)+'\n')

def load():
    meta=json.loads((FOLDER/'prepared.json').read_text())
    assert meta['arm']=='typed' and digest(FOLDER/'menu.json')==meta['menu']
    assert digest(FOLDER/'wire.npz')==meta['arrays']['wire.npz']
    with np.load(FOLDER/'wire.npz',allow_pickle=False) as raw:d=dict(raw)
    assert str(d['digest'])==meta['dataset']
    cfg=json.loads((FOLDER/'menu.json').read_text())
    return meta,cfg,d

def classify(cfg,d):
    menu=cfg['catalog']
    g=d['gold']
    starts=np.cumsum(d['lens'])-d['lens']
    count=np.bincount(g[:,0])
    first=count.cumsum()-count
    assert (count>=2).all() and (g[first+count-1,1]+1==d['lens']).all()
    assert np.array_equal(np.repeat(np.arange(len(count)),count),g[:,0])
    assert np.array_equal(np.where(g[:,2]==0)[0],first+count-1)
    assert (g[:,1]>=0).all() and (g[:,1]<d['lens'][g[:,0]]).all()
    assert np.unique(d['wire'][starts[g[:,0]]+g[:,1]]).size==1
    op=np.array(menu['ops'])[g[first,2]]
    draw=np.array([k.startswith('tool.draw-') for k in op])
    supplemental=d['module']>0
    social=(op=='tool.dialog-reply')&(count==2)
    return starts,first,count,{'all':np.ones(len(count),bool),'drawing':draw,'dialogue':~(draw|supplemental),
                            'catalogue':social,'structured_dialogue':~(draw|supplemental|social),'supplements':supplemental}

def masks(cfg,d,starts):
    # For a fixed catalog every pointer mask is a deterministic function of
    # (class vector, current choose position, operation, slot). Check every target.
    menu=cfg['catalog']
    offset=len(menu['public'])
    g=d['gold']
    width=np.array(list(map(len,menu['slots'])))
    assert len(width)==67 and g.shape[1]==3+width.max()
    expected=width[g[:,2]]
    domain=np.asarray(menu['domain'],bool)
    for j,at in enumerate(g[:,3:].T):
        ok=expected>j
        assert ((at>=0)==ok).all() and (at[~ok]==-1).all()
        assert (at[ok]<offset+g[ok,1]).all()
        dynamic=at>=offset
        symbol=at+1
        symbol[dynamic]=d['wire'][starts[g[dynamic,0]]+at[dynamic]-offset]
        assert domain[g[ok,2],j,d['types'][symbol[ok]]].all()
    return int(expected.sum())

def prefixes(d,starts):
    # prepare.py assigns a single dictionary ID to each distinct (type,
    # sequence of role/value/term triples). Dict keys here are the actual
    # variable-length bytes, so a Python hash collision never merges inputs.
    seq=memoryview(d['wire']).cast('B')
    g=d['gold']
    obs=np.empty(len(g),np.int32)
    keys={}
    for i,(a,k) in enumerate(zip((4*starts[g[:,0]]).tolist(),(4*(g[:,1]+1)).tolist())):
        block=seq[a:a+k].tobytes()
        obs[i]=keys.setdefault(block,len(keys))
    return obs,len(keys)

def membership(ids,size,in_train):
    return np.bincount(ids[in_train],minlength=size)

def check_prefix_history(g,obs,first):
    # Prefix includes actual operation wires, all outputs and prior choose
    # markers. Verify previous decision targets independently, never use
    # current or future labels to build an observation.
    depth=np.arange(len(g))-first[g[:,0]]
    rep=np.full(obs.max()+1,-1,np.int32)
    rep[obs]=np.arange(len(g))
    tied=np.where(rep[obs]!=np.arange(len(g)))[0]
    other=rep[obs[tied]]
    assert np.array_equal(depth[tied],depth[other])
    for i in range(1,int(depth[tied].max())+1):
        use=depth[tied]>=i
        assert np.array_equal(g[tied[use]-i,1:],g[other[use]-i,1:])
    return depth,rep

def conflicts(g,obs,dev,rep,depth):
    disagree=(g[:,2:]!=g[rep[obs],2:]).any(1)
    ids=np.unique(obs[disagree])
    samples=[]
    for x in ids:
        idx=np.where(obs==x)[0]
        samples.append({'observation':int(x),'decision':int(depth[idx[0]]),
                        'indices':idx.tolist(),'rows':g[idx,0].tolist()})
    def split(ii):
        labels=Counter(tuple(a) for a in g[ii,2:])
        if len(labels)<2:return None
        return ('operation' if len({k[0] for k in labels})>1 else 'argument',
                len(ii),len(ii)-max(labels.values()))
    report={}
    for part,keep in [('train',~dev),('development',dev),('combined',np.ones(len(dev),bool))]:
        rows=[split([j for j in item['indices'] if keep[j]]) for item in samples]
        rows=[r for r in rows if r]
        report[part]={'decisions':int(keep.sum()),'distinct':int(np.count_nonzero(np.bincount(obs[keep]))),
                'conflicting_inputs':len(rows),'decisions_on_conflict':sum(n for _,n,_ in rows),
                'nonmodal_targets':sum(m for _,_,m in rows),'by_reason':dict(Counter(k for k,_,_ in rows))}
    return samples,report

def export_conflicts(cfg,d,first,count,starts,samples):
    # Recover source sessions in the signed release order. The JS checker
    # independently replays every exported target and confirms input bytes.
    ids=set(k for item in samples for k in item['rows'])
    selected={}
    row_id=0
    for batch in batches('typed',cfg['stamps'],Counter()):
        for group in batch:
            for j,row in enumerate(group):
                if row.get('example')=='context':continue
                assert bool(d['dev'][row_id])==(row['split']=='dev')
                if row_id in ids:selected[row_id]=group[:j+1]
                row_id+=1
    assert row_id==len(d['lens']) and len(selected)==len(ids)
    offsets=np.cumsum(d['sizes'])-d['sizes']
    for item in samples:
        item['records']=[]
        for r in item['rows']:
            symbols=d['wire'][starts[r]:starts[r]+d['lens'][r]]
            h=hashlib.sha256()
            for k in symbols:
                h.update(struct.pack('<BI',d['types'][k],d['sizes'][k]))
                h.update(d['features'][offsets[k]:offsets[k]+d['sizes'][k]].astype('<u4').tobytes())
            item['records'].append(dict(group=selected[r],sequence=h.hexdigest(),
                         targets=d['gold'][first[r]:first[r]+count[r],1:].tolist()))
    save(OUT/'clashes.json',samples)

def main():
    OUT.mkdir(exist_ok=True)
    meta,cfg,d=load()
    starts,first,count,groups=classify(cfg,d)
    valid=masks(cfg,d,starts)
    obs,n=prefixes(d,starts)
    g=d['gold']
    depth,rep=check_prefix_history(g,obs,first)
    dev=d['dev'][g[:,0]]
    samples,details=conflicts(g,obs,dev,rep,depth)
    train_frequency=membership(obs,n,~dev)
    seen=train_frequency[obs]>0
    initial=seen[first]
    complete=np.logical_and.reduceat(seen,first)
    # A development decision may be missing in training even when the
    # prefix exists. Check each conflicting group, including STOP.
    absent=np.zeros(len(obs),bool)
    for item in samples:
        idx=item['indices']
        labels={tuple(g[j,2:]) for j in idx if not dev[j]}
        for j in idx:
            if dev[j] and labels and tuple(g[j,2:]) not in labels:absent[j]=True
    report={'dataset':meta['dataset'],'menu':meta['menu'],'array':meta['arrays']['wire.npz'],
            'catalogue_size':len(cfg['catalog']['public']),'checked_pointers':valid,'conflicts':details,
            'development':{},'by_completed_calls':{}}
    for key,mask in groups.items():
        use=mask&d['dev']
        at=dev&mask[g[:,0]]
        report['development'][key]=dict(train_rows=int((mask&~d['dev']).sum()),rows=int(use.sum()),
            identical_initial=int((initial&use).sum()),all_prefixes_seen=int((complete&use).sum()),
            decisions=int(at.sum()),decisions_seen=int((seen&at).sum()),seen_but_target_absent=int((absent&at).sum()))
    for j in range(int(depth.max())+1):
        ix=depth==j
        report['by_completed_calls'][j]=dict(train=int((ix&~dev).sum()),development=int((ix&dev).sum()),
            development_seen=int((ix&dev&seen).sum()),conflicting_inputs=sum(item['decision']==j for item in samples))
    print(json.dumps(report,indent=2),flush=True)
    save(OUT/'exact.json',report)
    export_conflicts(cfg,d,first,count,starts,samples)

if __name__=='__main__':main()
