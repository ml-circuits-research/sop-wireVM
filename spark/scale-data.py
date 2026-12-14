"""Bounded, resumable conversion of pinned raw sources. One independent manifest per shard."""
import argparse
from pathlib import Path
import os
import json
import re
import subprocess
import sys
import time
import pyarrow.parquet as pq
from wirevm import corpus

root=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))/'scale'
root.mkdir(parents=True,exist_ok=True)


def dialogues(source):
    if source=='soda':
        files=[root.parent/'train.parquet']
        offset=20000
    elif source=='stories':
        files=sorted(root.parent.glob('train-00000-of-00004-*.parquet'))
        offset=2000
    else:
        files=sorted(root.parent.glob('train-?????-of-00004.parquet'))
        offset=2000
    for path in files:
        for batch in pq.ParquetFile(path).iter_batches(batch_size=512):
            for r in batch.to_pylist():
                if offset:
                    offset-=1
                    continue
                if source=='soda':
                    names=list(dict.fromkeys(r['speakers']))
                    ts=[dict(role='speaker'+str(names.index(n)+1),text=t) for n,t in zip(r['speakers'],r['dialogue'])]
                elif source=='stories':
                    yield dict(text=r['text'])
                    continue
                else:
                    if r['source']!=source: continue
                    ts=[dict(role=t['role'],text=t['content']) for t in r['messages']]
                yield dict(turns=ts)


def split(source,limit):
    part=[]
    size=0
    for obj in dialogues(source):
        n=sum(len(t['text'].split()) for t in obj.get('turns',[obj]))
        if size and size+n>limit:
            yield part,size
            part,size=[],0
        part.append(obj)
        size+=n
    if part: yield part,size


def prepare(source,index,part,size,jobs):
    tag='scale-'+re.sub('[^a-z0-9-]','-',source)+'-'+str(index).zfill(4)
    path=root/(tag+'.jsonl')
    if (corpus.folder(tag)/'manifest.csv').exists():
        for _ in corpus.load(tag): pass
        print('verified',tag,flush=True)
        return
    with path.open('w') as f:
        for obj in part: f.write(json.dumps(obj)+'\n')
    licence={'soda':'CC-BY-4.0','stories':'CDLA-Sharing-1.0'}.get(source,'Apache-2.0')
    cmd=[sys.executable,'-m','wirevm.textdata','build','--name',tag,'--licence',licence,
         '--jobs',str(jobs),'--corpus' if source=='stories' else '--dialogues',str(path)]
    env=dict(os.environ,WIREVM_CACHE=str(root/'cache'/tag),WIREVM_READER='spacy-direct',SOP_NLU_SYNTAX_MODEL='en_core_web_lg')
    started=time.monotonic()
    print('reading',tag,len(part),size,flush=True)
    with (root/(tag+'.json')).open('w') as out:
        subprocess.run(cmd,env=env,stdout=out,check=True)
    print('complete',tag,round(time.monotonic()-started,2),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--sources',required=True)
    ap.add_argument('--jobs',type=int,default=12)
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--end',type=int)
    args=ap.parse_args()
    for source in args.sources.split(','):
        for i,(part,size) in enumerate(split(source,1000000)):
            if args.end is not None and i>=args.end:break
            if i>=args.start:prepare(source,i,part,size,args.jobs)
