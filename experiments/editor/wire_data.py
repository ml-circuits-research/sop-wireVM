"""Build an in-memory batch index of role/value pairs and supervised decision locations."""
from collections import defaultdict
from multiprocessing import get_context
from array import array
import time
import numpy as np
from shared import *
from wirevm.tools.editor_policy import (PUBLIC, const_features, demonstration, type_id,
                                        SLOTS, OPS, D, BINS, S, ARITY, mask)


def signature(features):
    return np.asarray(features,dtype='<u4').tobytes()


def chunk(sessions):
    return encode_rows(r for episode in sessions for _,r in prepared(episode))


def encode_rows(rows):
    bank={}
    wires=array('I')
    labels=array('i')
    lengths=[]
    count=0
    for row in rows:
        rep,answers=demonstration(*(parse(row[k]) for k in ('state','input','trace')))
        assert len(answers)==len(parse(row['calls']))+1
        if len(rep.types)>LIMITS['positions']:
            raise ValueError(f"{row['session']} turn {row['turn']} needs {len(rep.types)} positions, configured {LIMITS['positions']}")
        ids=[*map(type_id,PUBLIC),*rep.types]
        for step,op,*args in answers:
            for j,k in enumerate(args):
                if k>=0:
                    assert ACCEPT[op][j][ids[k]] and k<step+S
            labels.extend((count,step,op,*args))
        for fs,kind in zip(rep.features,rep.types):
            key=bytes([kind])+signature(fs)
            wires.append(bank.setdefault(key,len(bank)))
        lengths.append((len(rep.types),row['split']=='dev'))
        count+=1
    return list(bank),wires,labels,lengths


ACCEPT=mask()


def prepare(source=None):
    keys={b'\x00'+signature([(0,0,0)]):0}
    for w in PUBLIC:
        keys[bytes([type_id(w)])+signature(const_features(w))]=len(keys)
    assert len(keys)==S+1
    flat=[]
    samples=[]
    lengths=[]
    dev=[]
    start=time.monotonic()
    groups=batches_of_sessions(episodes() if source is None else source)
    with get_context('fork').Pool(int(os.getenv('WIREVM_SIM_WORKERS','8'))) as workers:
        for i,(bank,wires,labels,rows) in enumerate(workers.imap(chunk,groups)):
            mapping=np.fromiter((keys.setdefault(k,len(keys)) for k in bank),dtype=np.int32,count=len(bank))
            flat.append(mapping[np.asarray(wires)])
            targets=np.asarray(labels).reshape(-1,3+ARITY)
            targets[:,0]+=len(lengths)
            samples.append(targets)
            lengths.extend(k for k,_ in rows)
            dev.extend(d for _,d in rows)
            if i%100==0:
                print('turns',len(lengths),'unique wires',len(keys),'s',round(time.monotonic()-start,1),flush=True)
    code=np.frombuffer(b''.join(k[1:] for k in keys),dtype='<u4').reshape(-1,3)
    types=np.fromiter((k[0] for k in keys),dtype=np.uint8)
    sizes=np.fromiter(((len(k)-1)//12 for k in keys),dtype=np.int32)
    print(len(lengths),len(keys),len(code),np.percentile(lengths,[0,50,95,100]),max(sizes),flush=True)
    if VARIED:
        if source is None:assert len(dev)-sum(dev)==specification()['counts']['train.turns']
    return dict(features=code,types=types,sizes=sizes,wire=np.concatenate(flat),
             lens=np.asarray(lengths,np.int32),dev=np.asarray(dev,dtype=bool),gold=np.concatenate(samples),digest=fingerprint())


if __name__=='__main__':
    prepare()
