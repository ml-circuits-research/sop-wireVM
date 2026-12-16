"""Lossless, reusable CPU cache of float16 VSA windows and their original sparse target actions."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
import argparse,csv,json,os,struct,time
from wirevm import assistant,corpus,reading
from wirevm.stream import convert
from bpe_data import prev,root,base,write
folder=base/'points'
from wirevm.point_cache import pack,checksum,key

def build(name):
    while not (corpus.folder(name)/'manifest.csv').exists():time.sleep(8)
    target=folder/(name+'.vsa')
    manifest=folder/(name+'.json')
    vocab=json.loads((base.parent/'models/e16/current/vocab.json').read_text())
    schema=reading.declared_schema()
    identity=key(name,schema,vocab)
    if manifest.exists():
        row=json.loads(manifest.read_text())
        if all(row[k]==v for k,v in identity.items()) and row['sha256']==checksum(target):return name,row
    codec=assistant.Codec(schema,vocab,None,build_book=False)
    stats=Counter()
    group=[]
    start=time.monotonic()
    with target.with_suffix('.tmp').open('wb') as out:
        for _,split,ts in corpus.load(name):
            if split!='train':continue
            if not all(all(t['circuits']) for t in ts):
                stats['incomplete']+=1
                continue
            turns=convert(ts)
            if not any(t['role']=='assistant' for t in turns):
                stats['no_target']+=1
                continue
            stats['items']+=1
            stats['words']+=sum(len(t['text'].split()) for t in turns)
            group.extend(codec.chunks(turns))
            if len(group)>=192:
                out.write(pack(group))
                group.clear()
        if group:out.write(pack(group))
    target.with_suffix('.tmp').replace(target)
    result=dict(**identity,stats=dict(stats),sha256=checksum(target),bytes=target.stat().st_size,
                seconds=round(time.monotonic()-start,2))
    write(manifest,result)
    return name,result

def main(start,workers):
    assert assistant.DEVICE=='cpu'
    folder.mkdir(exist_ok=True,parents=True)
    plan=json.loads((prev/'train.json').read_text())['planned']
    out=root/'points.json'
    report=json.loads(out.read_text()) if out.exists() else {}
    with ProcessPoolExecutor(workers) as pool:
        for name,meta in pool.map(build,plan[start:]):
            report[name]=meta
            write(out,report)
            print(name,meta['stats']['items'],meta['bytes'],meta['seconds'],flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--start',type=int,default=88)
    ap.add_argument('--workers',type=int,default=4)
    opt=ap.parse_args()
    main(opt.start,opt.workers)
