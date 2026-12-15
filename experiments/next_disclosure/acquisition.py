"""Build a role-target prediction problem from future literal disclosures in training only."""
import json
import os
from pathlib import Path
import sys
import numpy as np
from panel import HERE as ENTRY,OUT as ORIGIN,sha,load,corpus,Readings,MODES
from score_catalog import literal
from prefixes import read,timeline
from wirevm.tools.disclosure import roles,overlaps
from wirevm.tools.open_catalog import Catalog
from wirevm.tools.discourse import surface

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['NEXTDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())
ARMS = ('schedule','prefix')
HELD = ('dev','test','soda')


def observations(turns,i,required,args):
    labels = []
    for k in required:
        v = args[k]
        unique = sum(surface(w)==surface(v) for w in args.values())==1
        old = unique and literal(v,turns[:i+1:2])
        new = unique and literal(v,turns[i+2:i+3]) and not literal(v,turns[:i+2])
        labels.append((int(old),int(new)))
    return labels


def prepare(split):
    schema,ds = corpus(split)
    train = split=='train'
    lib = Catalog(schema)
    names,desc,meta,tokens = roles(schema,lib.methods)
    info = load(ENTRY/('social.json' if split=='soda' else split+'.json'))
    if split=='soda':
        reader = Readings('rvss')
        syntax = {t[0][0]:reader.known[t[0][0]] for _,t in ds}
        assert sha(json.dumps([syntax[t[0][0]] for _,t in ds]).encode())==info['readings']['readings']
    else:
        syntax,sources = read(ds)
        assert sources==info['readings']
    path = ORIGIN/(split+'.npz')
    assert sha(path.read_bytes())==info['sha256']
    with np.load(path,allow_pickle=False) as pack:
        points,series = pack['points'],pack['series']
    if not train:
        path = ORIGIN/(split+'-moves.json')
        assert sha(path.read_bytes())==load(ENTRY/'frozen.json')['moves'][split]
        moves = iter(load(path))
    queries,keys,history,links,labels,steps = [],[],[],[],[],[]
    for d,(n,turns) in enumerate(ds):
        if train:
            when,call = next((i-1,c) for i,(_,c) in enumerate(turns) if c)
            method = lib.indices[call[0]]
            required = lib.methods[method].required
            if not set(required)<=call[1].keys() or not required:
                continue
        for i,_,_,anchor in timeline(turns):
            if train:
                if i==when:
                    break
                y = observations(turns,i,required,call[1])
                labels.append(y+[(0,0)]*(names.shape[1]-len(y)))
            else:
                method,_ = next(moves)[MODES.index('anticipation')]
                if anchor:
                    continue
            ids = series[d,:i//2+1]
            selected = names[method]
            queries.append(selected)
            keys.append((n,i))
            steps.append(i//2)
            history.append([points[ids[-1,1]],points[ids[:-1,1]].sum(0),points[ids[:,0]].sum(0)])
            links.append(overlaps([syntax[s] for s,_ in turns[:i+1]],selected,tokens))
    if not train:
        assert next(moves,None) is None
    history = np.array(history,dtype=np.float32)
    history /= np.linalg.norm(history,axis=-1,keepdims=True).clip(min=1.)
    fn = OUT/(split+'.npz')
    np.savez(fn,queries=np.array(queries),steps=np.array(steps),history=history,links=np.array(links,np.float32),
             labels=np.array(labels,np.float32),desc=desc,meta=meta)
    report = dict(protocol=PLAN,panel=sha(json.dumps(keys).encode()),size=len(keys),source=info['sha256'],
                  sha256=sha(fn.read_bytes()))
    if train:
        old,new = np.array(labels).transpose(2,0,1)
        active = (new.sum(1)>0) & ((np.array(queries)>0).sum(1)>1)
        report.update(old=int(old.sum()),new=int(new.sum()),primary=int(active.sum()),
                      with_old=int((active & (old.sum(1)>0)).sum()))
    print(split,report,flush=True)
    (HERE/(split+'.json')).write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    for s in sys.argv[1:]:
        prepare(s)
