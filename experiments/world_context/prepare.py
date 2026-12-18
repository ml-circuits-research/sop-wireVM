"""Publish compact train-only assignments and materialize the paired training slice."""
import base64
import csv
import gzip
import hashlib
import io
import json
import os
from collections import Counter, defaultdict
from contextlib import contextmanager
from itertools import zip_longest
from pathlib import Path
import numpy as np

from train import DEST, sha, source
from bank import require

root=Path(os.environ['WORKDIR'])
here=Path(__file__).resolve().parent
output=root/'editor-context-v1'


@contextmanager
def csvfile(name, header):
    with gzip.GzipFile(filename=str(output/name),mode='xb',mtime=0) as z, io.TextIOWrapper(z,encoding='utf8',newline='') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(header)
        yield writer


def histories():
    path=root/'donors.jsonl'
    pool=[json.loads(line) for line in path.read_bytes().splitlines()]
    seen=set()
    with csvfile('prefixes.csv.gz',['history','ordinal','source','session','turn','sha256']) as w:
        for i in range(0,2048,512):
            for line in (root/f'histories-{i}.jsonl').read_bytes().splitlines():
                h=json.loads(line)
                require(h['k']==len(seen) and h['sha256'] not in seen and h['wires']>100
                        and hashlib.sha256(h['snapshot'].encode()).hexdigest()==h['sha256'],'Invalid history')
                seen.add(h['sha256'])
                for pos,key in enumerate(h['ids']):
                    r=pool[key]
                    require(r['split']=='train' and r['turn']=='0','Out of split')
                    w.writerow([h['k'],pos,r['source'],r['session'],r['turn'],h['sha256']])
    require(len(seen)==2048,'Missing histories')


def partitions(k):
    with gzip.open(root/f'verified-{k}.gz','rb') as audit,gzip.open(root/f'recover-{k}.gz','rb') as pack:
        for a,b in zip(audit,pack,strict=True):
            src,sid,digest,n,key,old,_=json.loads(a)
            i,count,sample,history,status,steps,*rest=json.loads(b)
            causes=rest[1] if len(rest)>1 else []
            expected=(key+512*len(causes))%2048 if status=='alternate' else key
            require(n==count and expected==history and (old==status or old=='answer change' or
                    status=='alternate' and 1<=len(causes)<=3 and key>=0 and old not in ('long','short')),
                    'Mismatched record')
            yield i,src,sid,digest,n,history,sample,status,steps,rest[0] if rest else [],key,causes


def ordered():
    for group in zip_longest(*(partitions(k) for k in range(10))):
        yield from (item for item in group if item is not None)


def prepare():
    manifest,menu=source('typed')
    path=DEST/'typed/wire.npz'
    require(sha(path)==manifest['arrays']['wire.npz'],'Mismatched baseline')
    with np.load(path,allow_pickle=False) as data:
        labels=data['gold']
        ends=np.flatnonzero(labels[:,2]==0)+1
        indices=np.flatnonzero((data['module']==0)&~data['dev'])
        width=len(menu['public'])
        sizes=data['sizes'][:width+1]
        fields=data['features'][:sum(map(int,sizes))].astype('<u4',copy=False)
        kinds=data['types'][:width+1]
    require(len(indices)==864502,'Unexpected train rows')
    vocabulary={}
    start=0
    for size,kind in zip(sizes,kinds):
        end=start+int(size)
        key=bytes([kind])+fields[start:end].tobytes()
        require(key not in vocabulary,'Catalogue collision')
        vocabulary[key]=len(vocabulary)
        start=end
    output.mkdir(exist_ok=False)
    histories()
    counts=Counter()
    categories=defaultdict(Counter)
    prior=Counter()
    sample_ids=[]
    long_ids=[]
    wires=[]
    lens=[]
    gold=[]
    cursor=0
    writer=csvfile('assignments.csv.gz',['recipe','source','session','source_sha256','supervised','first_history','failed_pairings','history_attempt','status','paired_pilot','turns_and_wires_and_length_and_decisions'])
    with writer as table:
        for pos,(i,src,sid,digest,n,k,sample,status,steps,targets,first,causes) in enumerate(ordered()):
            ok=status in ('long','catalogue','alternate')
            require(i==pos and len(steps)==n*ok and len(targets)==n*sample*ok,'Missing request')
            table.writerow([i,src,sid,digest,n,first,'|'.join(causes),k,status,int(sample),json.dumps(steps,separators=(',',':'))])
            counts[status]+=n
            if i%50000==0:print('rows',cursor,len(wires),len(vocabulary),flush=True)
            for j,idx in enumerate(indices[cursor:cursor+n]):
                y=labels[ends[idx-1] if idx else 0:ends[idx]]
                domain='drawing' if menu['ops'][y[0,2]].startswith('tool.draw-') else 'dialogue'
                for group in ('all',domain,'source/'+src):
                    c=categories[group]
                    c['requests']+=1
                    c['long']+=ok
                    c['pilot']+=sample
                    c['pilot_long']+=sample and ok
                if ok:
                    turns,context,positions,decisions=steps[j]
                    require(turns>=10 and context>100 and positions<=menu['positions'] and decisions==len(y),'Invalid extension')
                    prior[context]+=1
                if not sample:continue
                sample_ids.append(int(idx))
                if not ok:continue
                symbols,actions=targets[j]
                require(len(symbols)==positions and len(actions)==decisions,'Invalid encoded recipe')
                require(np.array_equal(y[:,2],[a[1] for a in actions]),'Operation order differs')
                for label,action in zip(y,actions):
                    a=np.asarray(action[2:])
                    b=label[3:]
                    require(np.array_equal(a<width,b<width) and np.array_equal(a[a<width],b[b<width])
                            and np.all(a<width+action[0]),'Invalid argument identity or future pointer')
                    gold.append([len(lens),*action])
                long_ids.append(int(idx))
                lens.append(positions)
                for key in symbols:
                    symbol=base64.b64decode(key,validate=True)
                    wires.append(vocabulary.setdefault(symbol,len(vocabulary)))
            cursor+=n
    require(cursor==len(indices),'Incomplete corpus')
    unique=list(vocabulary)
    sizes=np.array([len(b)//12 for b in unique],np.int32)
    types=np.array([b[0] for b in unique],np.uint8)
    features=np.frombuffer(b''.join(b[1:] for b in unique),dtype='<u4').reshape(-1,3)
    require(len(features)==sizes.sum() and np.all(sizes>0),'Malformed features')
    arrays=dict(sizes=sizes,types=types,features=features,lens=np.array(lens,np.int32),
                wire=np.array(wires,np.int32),gold=np.array(gold,np.int32),
                ids=np.array(long_ids,np.int32),selection=np.array(sample_ids,np.int32))
    np.savez(root/'pilot.npz',**arrays)
    summary=dict(variant='twice',base=manifest['arrays']['wire.npz'],donors=sha(root/'donors.jsonl'),
                 recipes=pos+1,counts=counts,groups=dict(categories),prior=prior,
                 inputs={p.name:sha(p) for p in sorted(output.glob('*.gz'))},
                 code={p:sha(here/p) for p in ['prepare.py','verify.mjs','pack.mjs','sources.py','history.mjs','pair.mjs','catalogue.mjs','split.py']},
                 pilot={k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in arrays.items()})
    (output/'edition.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(counts,dict(list(categories.items())[:2]),flush=True)


if __name__=='__main__':
    prepare()
