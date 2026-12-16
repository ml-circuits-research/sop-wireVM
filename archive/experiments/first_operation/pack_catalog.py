"""Pack every user decision, including the first. Future operation labels live only in train."""
import json
import sys
import numpy as np

from panel import HERE,OUT,PLAN,sha,load,corpus,READER,Readings
from prefixes import read, timeline
from wirevm.tools.open_catalog import Catalog,WIDTH


def labels(turns,catalog):
    future = -100
    result = []
    for i in reversed(range(0,len(turns),2)):
        call = turns[i+1][1]
        if call:
            future = catalog.indices[call[0]]
        result.append((int(bool(call)),future))
    return result[::-1]


def pack(split):
    schema,ds = corpus(split)
    lib = Catalog(schema)
    train = split=='train'
    if split=='soda':
        inputs = load(HERE/'soda.json')
        reader = Readings('rvss')
        texts = [turns[0][0] for _,turns in ds]
        assert sha(json.dumps(ds).encode())==inputs['panel']
        assert sha(json.dumps([reader.known[s] for s in texts]).encode())==inputs['readings']
        syntax = {s:reader.known[s] for s in sorted(set(texts))}
    else:
        syntax,inputs = read(ds)
        if train:
            assert inputs['digest']==load(HERE.parent/'text_witnesses/train.json')['digest']
        else:
            assert inputs['reader']==READER
    ids = {s:i+1 for i,s in enumerate(syntax)}
    v = np.zeros((len(ids)+1,WIDTH*2),np.float32)
    match = np.zeros((len(ids)+1,*lib.empty.shape),np.float16)
    for s,j in ids.items():
        v[j],match[j] = lib.encode(syntax[s])
    print(split,len(ids),'observations',flush=True)
    steps = max(len(turns)//2 for _,turns in ds)
    series = np.zeros((len(ds),steps,3),np.int32)
    target = np.full((len(ds),steps,2),-100,np.int32)
    keys = []
    for b,(name,turns) in enumerate(ds):
        for i,(before,_),user,prev in timeline(turns):
            keys.append((name,i))
            series[b,i//2] = (ids[before] if i else 0,ids[user],lib.indices[prev]+1 if prev else 0)
        if train:
            target[b,:len(turns)//2] = labels(turns,lib)
    assert not np.any(series[:,:,1]==0) or np.all(target[series[:,:,1]==0]==-100)
    fn = OUT/(split+'.npz')
    np.savez(fn,points=v,matches=match,desc=lib.desc,frames=lib.frames,series=series,targets=target)
    info = dict(protocol=PLAN,keys=sha(json.dumps(keys).encode()),dialogues=len(ds),
                turns=len(keys),methods=len(lib.methods),readings=inputs,sha256=sha(fn.read_bytes()))
    if train:
        info.update(logged=int((target[:,:,0]==1).sum()),with_future=int((target[:,:,1]>=0).sum()))
        assert info['logged']==50623
    print(split,info,flush=True)
    (HERE/(split+'.json' if split!='soda' else 'social.json')).write_text(json.dumps(info,indent=2)+'\n')


if __name__=='__main__':
    for split in sys.argv[1:]:
        pack(split)
