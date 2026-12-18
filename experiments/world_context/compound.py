"""Pack the extra bindings using the original bank vocabulary and exact parent inputs."""
import csv, gzip, hashlib, io, json, os
from pathlib import Path
from collections import Counter
from heapq import merge
import numpy as np
from bank import require
from train import sha,source

root=Path(os.environ["WORKDIR"])
out=root/'editor-compound-context-v1'
src=Path('../sop-llm-dataset/dataset/assistant')


def read_part(k):
    with gzip.open(root/f'compound-{k}.gz','rt') as f:
        for line in f:
            row=json.loads(line)
            require(row['index']%4==k,'Wrong partition')
            yield row


def freeze():
    plans=json.loads((root/'multi-train.json').read_bytes())
    original=json.loads((root/'supplements.json').read_bytes())
    _,menu=source('typed')
    width=len(menu['public'])+1
    vocab={}
    with np.load(root/'supplement.npz',allow_pickle=False) as data:
        require(all(hashlib.sha256(data[k].tobytes()).hexdigest()==v for k,v in original['arrays'].items()),'Old inputs changed')
        types=data['types']
        sizes=data['sizes']
        flat=data['features'].astype('<u4',copy=False).tobytes()
        offset=0
        for kind,n in zip(types[:width],sizes[:width],strict=True):
            length=int(n)*12
            vocab[bytes([kind])+flat[offset:offset+length]]=len(vocab)
            offset+=length
        labels=data['gold']
        ends=np.flatnonzero(labels[:,2]==0)+1
        tail=int(ends[-437])
        same=labels[tail:,1:]
        lens0=data['lens'][-436:]
    require(len(vocab)==width and len(plans)==436 and len(ends)==4990,'Different sample')
    ids=[];lens=[];gold=[]
    sessions=Counter()
    long=Counter()
    seen=set()
    recipe=io.StringIO()
    table=csv.writer(recipe,lineterminator='\n')
    table.writerow(('slot','session','history','prior_turns','prior_wires','positions'))
    for i,r in enumerate(merge(*(read_part(k) for k in range(4)),key=lambda r:r['i'])):
        ix=i%436 if i<4554 else i-4554
        seq=plans[ix]
        require(i==r['i'] and ix==r['index'] and r['session']==seq[-1]['session'] and
                all(t['split']=='train' for t in seq),'Different target')
        key=r['key']
        n=len(r['types'])
        require(n<=menu['positions'] and r['labels'][-1][1]==0 and r['labels'][-1][0]==n-1,'Broken target')
        sessions[r['session']]+=1
        if key>=0:
            require(i<4554 and key<2048 and r['clock']>=10 and r['before']>100 and
                    (ix,key) not in seen,'Invalid or reused extension')
            seen.add((ix,key))
            long[seq[-1]['category']]+=1
        table.writerow((i,r['session'],key,r['clock'],r['before'],n))
        for kind,features in zip(r['types'],r['features'],strict=True):
            key=bytes([kind])+np.asarray(features,dtype='<u4').tobytes()
            ids.append(vocab.setdefault(key,len(vocab)))
        lens.append(n)
        for label in r['labels']:gold.append([i,*label])
    require(len(lens)==4990 and len(sessions)==436 and np.array_equal(lens[-436:],lens0)
            and np.array_equal(np.array(gold[-len(same):])[:,1:],same),'Original targets changed')
    arrays=dict(sizes=np.array([len(x)//12 for x in vocab],np.int32),
                types=np.array([x[0] for x in vocab],np.uint8),wire=np.array(ids,np.int32),
                features=np.frombuffer(b''.join(x[1:] for x in vocab),dtype='<u4').reshape(-1,3),
                lens=np.array(lens,np.int32),gold=np.array(gold,np.int32))
    out.mkdir(exist_ok=True)
    np.savez(root/'compound.npz',**arrays)
    blob=recipe.getvalue().encode()
    (out/'bindings.csv.gz').write_bytes(gzip.compress(blob,mtime=0))
    report=dict(sources={k:sha(src/k/'edition.json') for k in ('editor-context-v1','editor-multipart-v1')},
                counts=dict(total=len(lens),long=len(seen),long_by_case=long,
                            sessions=len(sessions),repeats=Counter(sessions.values()),
                            texts=len(set(seq[-1]['text'] for seq in plans))),
                code={k:sha(Path(__file__).with_name(k)) for k in ('compound.py','compound.mjs','requests.py')},
                bindings_sha256=hashlib.sha256(blob).hexdigest(),
                arrays={k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in arrays.items()})
    raw=json.dumps(report,indent=2)+'\n'
    (root/'compound.json').write_text(raw)
    (out/'edition.json').write_text(raw)
    print(report['counts'])

if __name__=='__main__':freeze()
