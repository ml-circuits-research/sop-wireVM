"""Independent comparison of projected features, every legal target and visible graph."""
from argparse import ArgumentParser
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace
import numpy as np

from prepare_roles import OUT, HERE, REF, SOURCE, NODE, MODULES, sha, save
from role_data import bank_arrays, check, dependencies, load_inputs, prepared, read, schedule


def offsets(length):
    return np.cumsum(length,dtype=np.int64)-length


def flat(starts,length):
    """Gather variable-length spans into one continuous array of indices."""
    return np.repeat(starts.astype(np.int64)-offsets(length),length)+np.arange(int(length.sum()),dtype=np.int64)


def item(raw,linked,starts,edges,position):
    return SimpleNamespace(**raw,linked=linked,starts=starts,edges=edges,position=position,
        refcounts=np.diff(starts),features_at=offsets(raw['sizes']),wire_at=offsets(raw['lens']))


def old_full():
    path = Path(os.environ['R'])/'bank'
    verification = read(path/'verified.json')
    check(SOURCE/'wire.npz',verification['input'])
    for name,h in verification['arrays'].items():
        check(path/name,h)
    for name,h in verification['source'].items():
        check(REF/name,h)
    def file(name,dtype='<u4'):
        return np.memmap(path/name,dtype=dtype,mode='r')
    with np.load(SOURCE/'wire.npz',allow_pickle=False) as f:
        raw = dict(f)
    return item(raw,file('linked').reshape(-1,3),file('starts'),file('edge').reshape(-1,2),
                file('positions','<i4'))


def old_sample():
    # Frozen encoder, directly on the same small set. Recode in memory.
    from sample import sample
    batch = json.dumps(list(sample())).encode()
    config,line = subprocess.check_output([*NODE,'experiments/compare/encode.mjs','typed'],
        input=b'null\n'+batch+b'\n').splitlines()
    assert sha256(line).hexdigest()==read(HERE/'policy-check.json')['controlDigest']
    cfg,rows = json.loads(config),json.loads(line)
    blocks = [bytes(13)]+[base64.b64decode(s) for s in cfg['constants']+rows['bank']]
    sizes = np.array([(len(b)-1)//12 for b in blocks])
    f = np.frombuffer(b''.join(b[1:] for b in blocks),dtype='<u4').reshape(-1,3)
    groups = np.split(f, np.cumsum(sizes)[:-1])
    script = """
import {space} from './experiments/references/space.mjs'
import {readFileSync} from 'node:fs'
const {config,groups} = JSON.parse(readFileSync(0))
console.log(JSON.stringify(groups.map(space(config))))
"""
    from wirevm.tools.editor_policy import BINS
    bank = json.loads(subprocess.check_output([*NODE,'--input-type=module','-e',script],
        input=json.dumps(dict(config=dict(bins=BINS,constants=len(cfg['constants']),positions=cfg['catalog']['positions']),
                              groups=[part.tolist() for part in groups])).encode()))
    raw=dict(sizes=sizes,types=np.array([b[0] for b in blocks]),features=f,
             module=np.array([MODULES.index(k) for k,_ in rows['parts']]),
             dev=np.array([s=='dev' for _,s in rows['parts']]),weights=np.ones(len(MODULES)),
             lens=np.array(rows['lens']),wire=np.array(rows['wires'])+1+len(cfg['constants']),gold=np.array(rows['gold']))
    return item(raw,np.array([f for w in bank for f in w['linked']]),
                np.cumsum([0]+[len(w['edges']) for w in bank]),
                np.array([e for w in bank for e in w['edges']]),
                np.array([w.get('self',-1) for w in bank]))


def same_payload(old,new,src,dst):
    # Content, lexical buckets, role labels and namespace, after the standard
    # linked recoder removes addresses. Physical targets are verified separately.
    width = len(new.sizes)
    keys = np.unique(src.astype(np.int64)*width+dst)
    a,b = divmod(keys,width)
    assert np.array_equal(old.types[a],new.types[b])
    assert np.array_equal(old.sizes[a],new.sizes[b])
    assert np.array_equal(old.refcounts[a],new.refcounts[b])
    left = flat(old.features_at[a],old.sizes[a])
    right = flat(new.features_at[b],new.sizes[b])
    assert np.array_equal(old.linked[left],new.linked[right])


def check_targets(m,n,base):
    # Invert, rather than apply, the insertion used during preparation.
    size = len(base['public'])
    assert np.array_equal(m.lens,n.source_lens)
    for what in ('module','dev','weights'):
        assert np.array_equal(getattr(m,what),getattr(n,what))
    assert np.array_equal(m.lens+n.role_span[:,1],n.lens)
    assert n.lens.max()<=base['positions'] and np.all(n.role_span>=0)
    assert np.all(n.role_span[:,1]%2==0)
    assert np.array_equal(m.gold[:,[0,2]],n.gold[:,[0,2]])
    row,step,op=n.gold[:,:3].T
    assert np.all(row[1:]>=row[:-1]) and np.all(np.diff(step)[row[1:]==row[:-1]]>0)
    assert np.array_equal(row[op==0],np.arange(len(n.lens)))
    assert np.array_equal(step[op==0],n.lens-1)
    at,delta=n.role_span[row].T
    assert np.all(at+delta<=step)
    assert np.array_equal(step-delta,m.gold[:,1])
    ids=n.gold[:,3:]
    barrier=size+at[:,None]
    assert not np.any((ids>=barrier)&(ids<barrier+delta[:,None]))
    assert np.array_equal(np.where(ids<barrier,ids,ids-delta[:,None]),m.gold[:,3:])
    assert np.all(ids<size+step[:,None])
    allowed=np.array(base['domain'])
    arity=np.array([len(a) for a in base['slots']])
    for k,col in enumerate(ids.T):
        ok=col>=0
        assert np.array_equal(arity[op]>k,ok) and np.all(col[~ok]==-1)
        address,session=col[ok],row[ok]
        direct=address<size
        handles=address+1
        handles[~direct]=n.wire[n.wire_at[session[~direct]]+address[~direct]-size]
        assert allowed[op[ok],k,n.types[handles]].all()


def check_graph(m,n,cfg):
    size = len(cfg['public'])
    ids = np.arange(1,size+1)
    assert np.array_equal(m.position[ids],np.arange(size))
    assert np.array_equal(n.position[ids],np.arange(size))
    same_payload(m,n,ids,ids)
    assert np.array_equal(m.features[:m.features_at[size+1]],n.features[:n.features_at[size+1]])
    assert np.array_equal(m.edges[:m.starts[size+1]],n.edges[:n.starts[size+1]])
    assert np.all(n.edges[:n.starts[size+1],0]<size)
    core = cfg['classes']
    valid = np.array([w['type']=='dialog.category' and
        not any(k=='fresh' and v=='true' for k,_,v in w['slots']) for w in cfg['public']])
    pairs = visible = 0
    for a in range(0,len(n.lens),4096):
        b=min(a+4096,len(n.lens))
        seg=slice(a,b)
        lens=n.lens[seg]
        rows=np.repeat(np.arange(a,b),lens)
        start=n.wire_at[a]
        local=np.arange(len(rows))+start-n.wire_at[rows]
        after=n.wire[start:start+len(rows)]
        at,delta=n.role_span[rows].T
        extra=(local>=at)&(local<at+delta)
        src=m.wire[m.wire_at[a]:m.wire_at[a]+m.lens[seg].sum()]
        dst=after[~extra]
        assert len(src)==len(dst)
        same_payload(m,n,src,dst)
        assert np.array_equal(m.position[src],np.where(n.position[dst]<0,-1,
            n.position[dst]-np.where(local[~extra]>=at[~extra],delta[~extra],0)))
        # Every known choose position terminates exactly one visible prefix.
        g=n.gold[np.searchsorted(n.gold[:,0],a):np.searchsorted(n.gold[:,0],b)]
        stops=n.wire_at[g[:,0]]-start+g[:,1]
        assert np.array_equal(np.flatnonzero(n.position[after]==-1),stops)
        assert np.array_equal(n.position[after],np.where(n.position[after]<0,-1,local+size))
        end=np.repeat(g[:,1]+size,np.diff(np.r_[-1,stops]))
        refs=n.refcounts[after]
        edges=n.edges[flat(n.starts[after],refs)]
        assert np.all(edges[:,0]<np.repeat(end,refs))
        assert np.all(n.position[np.where(edges[:,0]<size,edges[:,0]+1,
            after[np.where(edges[:,0]<size,0,np.repeat(n.wire_at[rows]-start,refs)+edges[:,0]-size)])]>=0)
        # Check every old edge by mapping its target through this row's gap.
        orig=m.edges[flat(m.starts[src],m.refcounts[src])].astype(np.int64)
        index=np.repeat(np.flatnonzero(~extra),refs[~extra])
        orig[:,0]+=np.where(orig[:,0]>=size+at[index],delta[index],0)
        assert np.array_equal(orig,edges[~np.repeat(extra,refs)])
        visible+=len(edges)
        # Each new source points to the same vm.value as its corresponding
        # match, whose other two pointers target a base category and the source.
        sources=np.flatnonzero(extra)[::2]
        if not len(sources):
            continue
        matches=sources+1
        assert np.all(extra[matches])
        assert np.all(n.types[after[sources]]==core.index('frames.role-source'))
        assert np.all(n.types[after[matches]]==core.index('frames.role-match'))
        assert np.all(refs[sources]==1) and np.all(refs[matches]==3)
        value=n.edges[n.starts[after[sources]],0].astype(np.int64)
        body=n.edges[n.starts[after[matches],None]+np.arange(3),0]
        assert np.array_equal(body[:,0],value)
        assert np.all(body[:,1]<size) and np.all(valid[body[:,1]])
        assert np.array_equal(body[:,2],local[sources]+size)
        assert np.all(value>=size) and np.all(value<at[sources]+size)
        literal=after[n.wire_at[rows[sources]]-start+value-size]
        assert np.all(n.types[literal]==core.index('vm.value'))
        pairs+=len(sources)
    return int(pairs),int(visible)


def verify(path,full):
    deps=dependencies()
    report,cfg=prepared(path)
    assert (report['scope']=='full')==full
    base=read(SOURCE/'menu.json')['catalog']
    assert cfg['classes']==base['classes']+['frames.role-source','frames.role-match']
    assert all(v==cfg[k] for k,v in base.items() if k not in ('classes','domain'))
    assert np.array_equal(np.asarray(cfg['domain'])[:,:,:-2],base['domain'])
    assert not np.asarray(cfg['domain'])[:,:,-2:].any()
    m=old_full() if full else old_sample()
    raw,linked,starts,edges=bank_arrays(path)
    assert str(raw['digest'])==report['dataset']
    n=item(raw,linked,starts,edges,np.fromfile(path/'bank/positions',dtype='<i4'))
    assert np.array_equal(np.memmap(path/'bank/triples',mode='r',dtype='<u4'),n.features.ravel())
    assert np.array_equal(np.fromfile(path/'bank/sizes',dtype='<u4'),n.sizes)
    check_targets(m,n,cfg)
    pairs,visible=check_graph(m,n,cfg)
    assert pairs==report['pairs']
    orders=[]
    stats={}
    if full:
        census=read(HERE/'positions.json')
        for name,mask in [('training',~n.dev),('development',n.dev)]:
            stats[name]=dict(requests=int(mask.sum()),marked=int(np.count_nonzero(n.role_span[mask,1])),
                pairs=int(n.role_span[mask,1].sum()//2),max=int(n.lens[mask].max()))
            assert all(census[name]['all'][k]==v for k,v in stats[name].items())
        for model in ('toolVSS','wireVSS'):
            trace=read(Path(os.environ['R'])/'seed-731'/('twice-'+model)/'selected.json')
            for epoch,expected in enumerate(trace['orders']):
                if epoch==len(orders):
                    h=sha256()
                    for batch in schedule(raw,False,epoch):
                        h.update(batch.astype('<i4').tobytes())
                    orders.append(h.hexdigest())
                assert orders[epoch]==expected
    roles=np.unique(edges[:,1]).tolist()
    result=dict(scope=report['scope'],prepared=sha(path/'prepared.json'),dependencies=deps,roles=roles,
        edges=len(edges),visible_edges=visible,rows=len(n.lens),decisions=len(n.gold),args=int((n.gold[:,3:]>=0).sum()),
        shifted_args=int((n.gold[:,3:]!=m.gold[:,3:]).sum()),positions=int(n.lens.sum()),pairs=pairs,
        old_positions=int(m.lens.sum()),orders=orders,stats=stats)
    assert dependencies()==deps
    file=path/'verification.json'
    if file.exists():
        assert read(file)==result
    else:
        save(file,result)
    print('Verified',json.dumps({k:v for k,v in result.items() if k not in ('roles','orders','dependencies')}),flush=True)
    print('Pin verification',sha(file),flush=True)
    del n,m,raw,linked,starts,edges
    if full:
        data=load_inputs(path,sha(file))
        assert data.menu['dataset']==report['edition']['dataset'] and data.roles==roles
        print('Verified CPU loader',len(data.raw['wire']),len(data.offset),len(data.edges),flush=True)


if __name__=='__main__':
    parser=ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--small',action='store_true')
    mode.add_argument('--full',action='store_true')
    args=parser.parse_args()
    verify(OUT/('training-input' if args.full else 'sample-input'),args.full)
