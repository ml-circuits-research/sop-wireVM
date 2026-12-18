"""Exact structural controls and numerical Python versus browser export on real prefixes."""
import json,subprocess
import numpy as np
import torch
from distribute import pack_wire,archive
from train import DEST,sha
from recode import ROOT,HERE
from model import make
from extend import save

def pack(model,data,path):
    cfg=dict(data.menu,dataset=sha(DEST/'typed/menu.json'))
    parts,restored=pack_wire(model.mode,{k:v.cpu() for k,v in model.state_dict().items()},cfg)
    header=json.loads(parts['manifest.json'])
    header.update(variant=data.variant,roles=data.roles)
    parts['manifest.json']=json.dumps(header,sort_keys=True).encode()
    archive(path,parts)
    return restored

@torch.no_grad()
def check(model,data,folder):
    folder.mkdir(parents=True,exist_ok=True)
    mode=model.mode
    weights=folder/(mode+'.zip')
    model.load_state_dict(pack(model,data,weights))
    model.eval()
    c=dict(data.menu,dataset=sha(DEST/'typed/menu.json'),bins=16384,dim=1024)
    with np.load(DEST/'typed/wire.npz') as f:
        raw=f['features']
    offsets=np.cumsum(data.sizes)-data.sizes
    def features(i):return raw[offsets[i]:offsets[i]+data.sizes[i]].tolist()
    idx=np.concatenate([np.flatnonzero((~data.dev)&(data.actions==n))[:3] for n in range(2,6)])
    requests=[]
    for i in idx:
        wires=data.wire[data.starts[i]:data.starts[i]+data.lens[i]]
        types=np.concatenate([data.types[1:data.constants+1],data.types[wires]])
        steps=data.gold[data.before[i]:data.before[i]+data.actions[i],1]
        requests.append(dict(types=types.tolist(),f=[features(x) for x in wires],steps=steps.tolist()))
    file=folder/(mode+'-cases.json')
    save(file,dict(config=c,requests=requests,variant=data.variant))
    kernel=DEST/'preview/build/kernels.wasm'
    y=json.loads(subprocess.check_output(['node',str(HERE/'parity.mjs'),str(file),str(weights),str(kernel)]))
    encoding,ids,types,b,t=data.batch(idx)
    table=model.embed(*encoding)
    op,slots=model(table,ids,types,b,t[:,1])
    logits=op.float().cpu().numpy()
    values=slots.float().cpu().numpy()
    assert len(t)==sum(map(len,y))
    errors=[]
    masks=0
    for j,row in enumerate(q for rows in y for q in rows):
        assert row is not None
        assert np.argmax(logits[j])==np.argmax(row['logits'])
        errors.append(abs(logits[j]-row['logits']).max())
        for k,s in enumerate(row['scores']):
            a=values[j,k]
            assert set(np.flatnonzero(a>-1e4))==set(map(int,s))
            if s:
                assert np.argmax(a)==int(max(s,key=s.get))
                errors.extend(abs(a[int(i)]-v) for i,v in s.items())
            masks+=1
    # IEEE float32 operation reordering is expected across CUDA and Wasm.
    assert max(errors)<1e-3, max(errors)
    return dict(mode=mode,variant=data.variant,decisions=len(t),masks=masks,max_error=float(max(errors)),export=sha(weights))

def main(variant_only=None):
    from model import References
    from train import SMALL
    import gc
    stats=[]
    if variant_only not in (None,'twice'):raise ValueError(variant_only)
    for variant in ([variant_only] if variant_only else ('control','separate','linked')):
        dataset=References(variant)
        for mode in SMALL:
            torch.manual_seed(731)
            m=make(mode,dataset).cuda()
            stats.append(check(m,dataset,ROOT/'parity'/variant))
            print('wirevm parity',stats[-1],flush=True)
            del m
        del dataset
        gc.collect()
    save(ROOT/('twice-parity.json' if variant_only else 'parity.json'),stats)
if __name__=='__main__':
    import sys
    main(*sys.argv[1:])
