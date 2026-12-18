"""Isolated CPU-only compilation of the signed typed recipes with noun observations."""
import argparse
import base64
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import uuid
import numpy as np
from recipes import DEST, MODULES, batches, provenance

HERE = Path(__file__).resolve().parent
REF = HERE.parent / 'references'
SOURCE = DEST / 'typed'
OUT = Path(os.environ['R']).resolve() / 'role-observations'
NODE = ['node', '--v8-pool-size=1']
EDITION = json.loads((HERE / 'policy-check.json').read_text())['version']
RECODE = ('linked', 'separate', 'positions', 'edge', 'starts', 'triples', 'sizes')


def sha(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def save(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())


def verify_source():
    spec = json.loads((SOURCE / 'prepared.json').read_text())
    assert all(spec[k] == v for k, v in provenance('typed').items())
    assert sha(SOURCE / 'wire.npz') == spec['arrays']['wire.npz']
    assert sha(SOURCE / 'menu.json') == spec['menu'] == EDITION['sourceMenu']
    assert sha(OUT / 'role-observations.json') == EDITION['observer']
    return spec


def implementations():
    paths = [HERE / x for x in ('prepare_roles.py','encode-roles.mjs','reference-policy.mjs',
             'replay.mjs','policy-check.json','build-results.json')]
    paths += [REF / 'space.mjs', REF / 'recode.mjs', HERE.parent / 'compare/sampling.py']
    paths += [HERE.parents[1] / 'browser/experimental/role-observations/provider.mjs']
    return {str(p.relative_to(HERE.parents[1])):sha(p) for p in paths}


def send(p, batch):
    p.stdin.write(json.dumps(batch,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
    p.stdin.flush()
    line = p.stdout.readline()
    if not line:
        raise RuntimeError('Role observer replay failed')
    return json.loads(line)


@contextmanager
def encoders(workers):
    children = []
    try:
        for _ in range(workers):
            children.append(subprocess.Popen([*NODE, str(HERE/'encode-roles.mjs')],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE))
        configs = [json.loads(p.stdout.readline()) for p in children]
        cfg = configs[0]
        assert all(c == cfg for c in configs) and cfg['edition'] == EDITION
        def ordered(stream):
            # Bounded, one outstanding batch per Node child. Consume exactly in
            # source order even if another worker completes sooner.
            stream = iter(stream)
            with ThreadPoolExecutor(workers) as pool:
                pending = deque()
                def enqueue(p):
                    batch = next(stream,None)
                    if batch is not None:
                        assert all(r['split'] in ('train','dev') for g in batch for r in g)
                        pending.append((p, pool.submit(send,p,batch)))
                for p in children:
                    enqueue(p)
                while pending:
                    p, result = pending.popleft()
                    data = result.result()
                    enqueue(p)
                    yield data
        yield cfg,ordered
    finally:
        for p in children:
            p.stdin.close()
        statuses = [p.wait() for p in children]
        assert not any(statuses), statuses


def source_arrays():
    with np.load(SOURCE/'wire.npz',allow_pickle=False) as f:
        return {k:f[k] for k in ('lens','gold','dev','module','weights','digest')}


def compare(old,lens,span,gold,size):
    assert np.array_equal(old['lens']+span[:,1],lens)
    assert np.array_equal(old['gold'][:,[0,2]],gold[:,[0,2]])
    at,extra = span[gold[:,0]].T
    assert np.all(at+extra<=gold[:,1])
    assert np.array_equal(old['gold'][:,1]+extra,gold[:,1])
    old_args = old['gold'][:,3:]
    shifted = old_args + (old_args>=size+at[:,None])*extra[:,None]
    assert np.array_equal(shifted,gold[:,3:])
    assert np.all(gold[:,3:]<size+gold[:,1,None])


def collect(stream,cfg,source):
    constants = cfg.pop('constants')
    keys = {bytes(13):0}
    for x in constants:
        keys[base64.b64decode(x,validate=True)] = len(keys)
    size = len(constants)
    assert len(keys) == size+1
    width = max(map(len,cfg['catalog']['slots']))
    dep = sha256()
    flat,labels,parts,lens,spans = [],[],[],[],[]
    count = 0
    start = time.monotonic()
    for j,r in enumerate(stream,1):
        def intern(s):
            key = base64.b64decode(s,validate=True)
            return keys.setdefault(key,len(keys))
        mapping = np.fromiter(map(intern,r['bank']),np.int32)
        flat.append(mapping[np.asarray(r['wires'],np.int32)])
        g = np.asarray(r['gold'],np.int32).reshape(-1,3+width)
        g[:,0] += len(lens)
        span = np.asarray(r['span'],np.int32).reshape(-1,2)
        assert len(span) == len(r['lens']) == len(r['parts'])
        assert sum(r['lens']) == len(r['wires'])
        if source:
            a,b = len(lens),len(lens)+len(span)
            assert np.array_equal(source['lens'][a:b]+span[:,1],r['lens'])
            assert np.array_equal(source['gold'][count:count+len(g),:3:2],g[:,:3:2])
        count += len(g)
        labels.append(g)
        parts.extend((MODULES.index(m),int(s=='dev')) for m,s in r['parts'])
        lens.extend(r['lens'])
        spans.append(span)
        dep.update(bytes.fromhex(r['digest']))
        if j in (1,10,25) or j%100==0:
            print('roles',j,len(lens),'rows',count,'decisions',len(keys),'symbols',
                  round(time.monotonic()-start,2),'s',flush=True)
    module,dev = np.asarray(parts,np.uint8).T
    dev = dev.astype(bool)
    lens = np.asarray(lens,np.int32)
    span = np.concatenate(spans)
    gold = np.concatenate(labels)
    old_lens = lens-span[:,1]
    if source:
        compare(source,lens,span,gold,size)
        for a,b in ((module,source['module']),(dev,source['dev'])):
            assert np.array_equal(a,b)
        weights = source['weights']
    else:
        weights = np.ones(len(MODULES))
    assert lens.max()<=cfg['catalog']['positions'] and np.all(old_lens>0)
    sizes = np.fromiter(((len(b)-1)//12 for b in keys),np.int32)
    types = np.fromiter((b[0] for b in keys),np.uint8)
    assert sizes.min()>0 and types.max()<len(cfg['catalog']['classes'])
    features = np.empty((int(sizes.sum()),3),dtype='<u4')
    # Bounded copy to avoid a second full list of all unique wires.
    start = 0
    chunk = []
    for i,b in enumerate(keys,1):
        chunk.append(b[1:])
        if len(chunk)==32768 or i==len(keys):
            block = np.frombuffer(b''.join(chunk),dtype='<u4').reshape(-1,3)
            features[start:start+len(block)] = block
            start += len(block)
            chunk.clear()
    assert start==len(features)
    return dict(lens=lens,source_lens=old_lens,role_span=span,gold=gold,wire=np.concatenate(flat),
              module=module,dev=dev,weights=weights,sizes=sizes,types=types,features=features), dep.hexdigest()


def recode(path,cfg,arrays):
    bank = path/'bank'
    bank.mkdir()
    arrays['features'].astype('<u4',copy=False).tofile(bank/'triples')
    arrays['sizes'].astype('<u4').tofile(bank/'sizes')
    from wirevm.tools.editor_policy import BINS
    spec = dict(constants=len(cfg['public']),positions=cfg['positions'],bins=BINS)
    subprocess.run([*NODE,str(REF/'recode.mjs'),str(bank),json.dumps(spec)],check=True)
    info = dict(config=spec,input=sha(path/'wire.npz'),requests=len(arrays['lens']),steps=len(arrays['gold']),
        source={k:sha(REF/k) for k in ('recode.mjs','space.mjs')},arrays={k:sha(bank/k) for k in RECODE})
    save(bank/'verified.json',info)
    return sha(bank/'verified.json')


def main():
    if not __debug__:
        raise RuntimeError('Do not disable validation checks')
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--full',action='store_true')
    mode.add_argument('--small',action='store_true')
    p.add_argument('--workers',type=int,choices=range(1,6),default=1)
    args = p.parse_args()
    assert not os.environ.get('CUDA_VISIBLE_DEVICES',''), 'CPU only'
    assert Path(os.environ.get('ROLE_BUILD',OUT)).resolve()==OUT
    dest = OUT/('training-input' if args.full else 'sample-input')
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    if args.full and shutil.disk_usage(OUT).free<8*1024**3:
        raise RuntimeError('Insufficient disk for independent arrays')
    stage = OUT/('.'+dest.name+'-'+uuid.uuid4().hex)
    stage.mkdir(mode=0o700)
    print('staging',stage,flush=True)
    inputs = implementations()
    spec = verify_source()
    source = source_arrays() if args.full else None
    source_manifest = sha(SOURCE/'prepared.json')
    counts = Counter()
    with encoders(args.workers) as (cfg,ordered):
        assert cfg['stamps']==json.loads((SOURCE/'menu.json').read_text())['stamps']
        if args.full:
            stream = batches('typed',cfg['stamps'],counts)
        else:
            from sample import sample
            stream = [list(sample())]
        arrays,stream_hash = collect(ordered(stream),cfg,source)
    if args.full:
        assert counts==spec['counts'] and stream_hash==spec['stream']
        assert str(source['digest'])==spec['dataset']
    else:
        control = bytes.fromhex(json.loads((HERE/'policy-check.json').read_text())['programDigest'])
        assert stream_hash==sha256(control).hexdigest()
    save(stage/'menu.json',cfg)
    np.savez(stage/'wire.npz',**arrays,digest=spec['dataset'],edition=EDITION['dataset'])
    bank = recode(stage,cfg['catalog'],arrays)
    assert verify_source()==spec and inputs==implementations()
    assert sha(SOURCE/'prepared.json')==source_manifest
    summary = dict(scope='full' if args.full else 'sample',arm='typed-roles',edition=EDITION,source=source_manifest,
        implementation=inputs,dataset=spec['dataset'],stream=stream_hash,counts=dict(counts),
        modules={name:[int(np.sum((arrays['module']==k)&(arrays['dev']==v))) for v in (False,True)]
                 for k,name in enumerate(MODULES)},
        menu=sha(stage/'menu.json'),arrays={'wire.npz':sha(stage/'wire.npz')},bank=bank,
        decisions=len(arrays['gold']),rows=len(arrays['lens']),symbols=len(arrays['types']),
        positions=int(arrays['lens'].max()),pairs=int(arrays['role_span'][:,1].sum()//2))
    save(stage/'prepared.json',summary)
    (stage/'prepared.sha256').write_text(sha(stage/'prepared.json')+'\n')
    if dest.exists():
        raise FileExistsError(dest)
    stage.rename(dest)
    print('Complete',dest,summary['rows'],summary['decisions'],sha(dest/'prepared.json'),flush=True)


if __name__ == '__main__':
    main()
