"""SODA training conversations. Keep the initiating speaker only for direct replay."""
from collections import Counter
import csv
import gzip
from hashlib import sha256
import io
from itertools import groupby
import json
from pathlib import Path

ROOT = Path('../sop-llm-dataset/dataset')
# 110-119 were used for calibration in earlier rounds, 120-144 for evaluation.
TRAIN = range(110)


def parts(index):
    if index not in TRAIN:
        raise ValueError('Use only source modules assigned to training')
    root = ROOT / f'scale-soda-{index:04d}'
    with gzip.open(root / 'checksums.csv.gz','rt') as f:
        for item in csv.DictReader(f):
            data=gzip.decompress((root/(item['part']+'.gz')).read_bytes())
            if sha256(data).hexdigest()!=item['sha256']:
                raise ValueError('Source checksum mismatch')
            yield data


def counts(index):
    n=Counter()
    for data in parts(index):
        for line in data.splitlines()[1:]:
            item,split,turn,role,first,_=line.split(b',',5)
            if (split,role,first)==(b'train',b'speaker1',b'0'):
                n[item]+=1
    return Counter(n.values())


def survey():
    lengths=Counter()
    for index in TRAIN:
        lengths.update(counts(index))
    print(json.dumps(dict(modules=[min(TRAIN),max(TRAIN)],role='speaker1',split='train',
        sessions=sum(lengths.values()),messages=sum(i*n for i,n in lengths.items()),
        lengths=dict(sorted(lengths.items()))),indent=2))


if __name__=='__main__':
    survey()


def records(index):
    for data in parts(index):
        yield from csv.DictReader(io.StringIO(data.decode('utf-8')))


def streams(index):
    for item,rows in groupby(records(index), key=lambda r:r['item']):
        messages=[]
        for number,turn in groupby(rows,key=lambda r:int(r['turn'])):
            sentences=list(turn)
            if not all(s['split']=='train' and s['role']=='speaker1' for s in sentences):
                continue
            if [int(s['sentence']) for s in sentences]!=list(range(len(sentences))):
                break
            text=' '.join(s['text'] for s in sentences).strip()
            if not text:
                break
            messages.append(dict(turn=number,text=text))
        else:
            if messages and messages[0]['turn']==0:
                yield dict(family='soda',source=dict(module=f'scale-soda-{index:04d}',
                         item=item,role='speaker1',split='train'),messages=messages)


def generate(seed,count):
    """Select whole streams by length and seeded order, without inspecting tool results."""
    if count<1:
        raise ValueError('Expected a positive conversation count')
    if seed.startswith("soda-"):
        yield from cohort(seed,count)
        return
    def rank(value):
        return sha256(f'{seed}/{value}'.encode()).digest()
    seen=set()
    for index in sorted(TRAIN,key=rank):
        pool=[s for s in streams(index) if len(s['messages'])>=10]
        for row in sorted(pool,key=lambda s:rank(s['source']['item'])):
            item=row['source']['item']
            if item in seen:
                continue
            seen.add(item)
            yield row
            if len(seen)==count:
                return
    raise ValueError('The long source cohort is exhausted')


def cohort(seed,count,*,interactive=False):
    """One train shard per batch. Draw disjoint speakers for recorded and open streams."""
    code, index=seed.rsplit('-',1)
    if code not in ('open','soda') or interactive != (code=='open') or not index.isdigit() or count<1:
        raise ValueError('Expected a positive count and the seed design-shard')
    shard=int(index)
    if shard in (73,88):
        raise ValueError('The two pilot shards are reserved')
    def rank(s):
        return sha256(f"streams/{s['source']['item']}".encode()).digest()
    pool=[s for s in streams(shard) if bool(rank(s)[0]&1)==interactive and
          (interactive or len(s['messages'])>=6)]
    if len(pool)<count:
        raise ValueError('Not enough distinct source conversations')
    for s in sorted(pool,key=rank)[:count]:
        if not interactive:
            yield s
            continue
        origin=s['source']
        # This is a source of topics, never a sequence of tasks or an answer key.
        family=modalities()[rank(s)[1]%len(modalities())]
        style=dict(module=origin['module'],item=origin['item'],topic=s['messages'][0]['text'],
                   interests=family)
        yield dict(family='open-'+family,style=json.dumps(style,ensure_ascii=False),
                   nodes=[],entities=[],arrows=[],questions=[])


def modalities():
    return ('conversation','diagram','mixed')


def interactive(seed,count):
    yield from cohort(seed,count,interactive=True)
