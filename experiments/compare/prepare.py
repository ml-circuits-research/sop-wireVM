"""Build transient arrays for a fixed, verified release. No session snapshots in the cache."""
import sys, time, subprocess, base64, multiprocessing
from array import array
import numpy as np
from recipes import *
from gemma_data import worker_codec,LIMITS

def init(arm):
    global child
    child=subprocess.Popen(['node',str(HERE/'encode.mjs'),arm],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
def request(batch):
    child.stdin.write(json.dumps(batch,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
    child.stdin.flush()
    line=child.stdout.readline()
    if not line:raise RuntimeError('Encoder failed')
    return json.loads(line)
def work(batch):
    rep=request(batch)
    if not rep['language']:return rep,(),(),()
    codec=worker_codec()
    tokens=array('i')
    prefix=[]
    lengths=[]
    for text,calls in rep.pop('language'):
        x=codec.encode(text)
        y=codec.encode(calls)
        if codec.decode(y)!=calls:raise ValueError('Lossy program')
        if len(x)+1+LIMITS['programTokens']>LIMITS['languageTokens'] or len(y)+1>LIMITS['programTokens']:
            raise ValueError('No truncation')
        prefix.append(len(x)+1)
        lengths.append(len(x)+len(y)+2)
        tokens.append(codec.bos_id())
        tokens.extend(x)
        tokens.extend(y)
        tokens.append(106)
    return rep,tokens,prefix,lengths

def main(arm):
    out=DEST/arm
    out.mkdir(exist_ok=True,parents=True)
    info=provenance(arm)
    def describe():
        init(arm)
        d=request(None)
        child.stdin.close()
        assert child.wait()==0
        return d
    cfg=describe()
    keys={base64.b64encode(bytes(13)).decode():0}
    for x in cfg.pop('constants'):keys[x]=len(keys)
    assert len(keys)==1+len(cfg['catalog']['public'])
    width=max(map(len,cfg['catalog']['slots']))
    counts=Counter()
    dep=sha256()
    columns=[]
    flat,targets,parts,lens=[],[],[],[]
    tokens=array('i')
    lengths,prefix=[],[]
    t=time.monotonic()
    with multiprocessing.get_context('fork').Pool(int(os.getenv('PROCS',12)),init,(arm,)) as pool:
        for j,(r,tok,pre,n) in enumerate(pool.imap(work,batches(arm,cfg['stamps'],counts))):
            mapping=np.fromiter((keys.setdefault(x,len(keys)) for x in r['bank']),np.int32)
            if arm=='symbols':columns.append(mapping[np.asarray(r['columns'],np.int32)])
            flat.append(mapping[np.asarray(r['wires'],np.int32)])
            labels=np.asarray(r['gold'],np.int32).reshape(-1,3+width)
            labels[:,0]+=len(lens)
            targets.append(labels)
            parts.extend((MODULES.index(m),int(s=='dev')) for m,s in r['parts'])
            lens.extend(r['lens'])
            tokens.extend(tok)
            lengths.extend(n)
            prefix.extend(pre)
            dep.update(bytes.fromhex(r['digest']))
            if j%200==0:print(arm,j,len(lens),len(keys),len(tokens),round(time.monotonic()-t),flush=True)
    for s in ('train','dev'):
        assert counts[s+'.held']+counts[s+'.included']==specification()['counts'][s+'.turns']
    sizes=np.fromiter(((len(k)*3//4-k.count('=')-1)//12 for k in keys),np.int32)
    raw=[base64.b64decode(k) for k in keys]
    kinds=np.fromiter((b[0] for b in raw),np.uint8)
    features=np.frombuffer(b''.join(b[1:] for b in raw),dtype='<u4').reshape(-1,3)
    assert sizes.sum()==len(features) and min(sizes)>0
    del raw,keys
    parts=np.array(parts,dtype=np.uint8)
    mod=parts[:,0]
    dev=parts[:,1].astype(bool)
    freq=np.bincount(2*mod+dev).reshape(-1,2)
    ratio=freq[:,1]/freq[:,0]
    weights=ratio/ratio[0]
    assert len(lens)==int(freq.sum())
    assert int(freq[0,0])==counts['train.included'] and int(freq[0,1])==counts['dev.included']
    info.update(counts=dict(counts),stream=dep.hexdigest(),modules={MODULES[k]:[int(a),int(b),float(weights[k])] for k,(a,b) in enumerate(freq)})
    common=dict(digest=info['dataset'],dev=dev,module=mod,weights=weights)
    if arm=='symbols':common.update(columns=np.concatenate(columns),changes=np.asarray(r['changes']))
    np.savez(out/'wire.npz',**common,features=features,sizes=sizes,types=kinds,lens=np.asarray(lens,np.int32),
             wire=np.concatenate(flat),gold=np.concatenate(targets))
    if arm not in ('baseline','symbols'):
        assert len(lens)==len(prefix) and len(tokens)==sum(lengths)
        np.savez(out/'language.npz',**common,prefix=np.asarray(prefix),offsets=np.cumsum([0,*lengths]),tokens=np.frombuffer(tokens,dtype=np.int32))
    info['arrays']={}
    for p in out.glob('*.npz'):
        with p.open('rb') as f:info['arrays'][p.name]=__import__('hashlib').file_digest(f,'sha256').hexdigest()
    (out/'menu.json').write_text(json.dumps(cfg))
    info['menu']=sha256((out/'menu.json').read_bytes()).hexdigest()
    assert all(info[k]==v for k,v in provenance(arm).items())
    print(info,flush=True)
    (out/'prepared.json').write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':main(sys.argv[1])
