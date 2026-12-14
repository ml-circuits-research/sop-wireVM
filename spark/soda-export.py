"""Publish syntax CSVs to a local dataset checkout. Verify bytes before any local cleanup."""
import argparse,csv,gzip,io,os,time
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus

def transfer(name):
    src=corpus.folder(name)
    dest=corpus.compressed_folder(name)
    dest.mkdir(parents=True,exist_ok=True)
    manifest=src/'manifest.csv'
    with manifest.open() as f:meta=next(csv.DictReader(f))
    count=int(meta['parts'])
    digest=sha256()
    sums=io.StringIO()
    writer=csv.writer(sums,lineterminator='\n')
    writer.writerow(['part','bytes','gzip_bytes','sha256','gzip_sha256'])
    def put(filename,data):
        target=dest/(filename+'.gz')
        if target.exists():
            payload=target.read_bytes()
            if gzip.decompress(payload)!=data:raise ValueError(f'Conflicting data at {target}')
        else:
            payload=gzip.compress(data,compresslevel=6,mtime=0)
            tmp=target.with_suffix('.partial')
            tmp.write_bytes(payload)
            if gzip.decompress(tmp.read_bytes())!=data:raise ValueError(target)
            tmp.replace(target)
        return payload
    raw=compressed=0
    for n in range(count):
        filename=f'part-{n:05d}.csv'
        path=src/filename
        data=path.read_bytes() if path.exists() else gzip.decompress((dest/(filename+'.gz')).read_bytes())
        if not 1<=data.count(b'\n')<=1000 or not data.endswith(b'\n'):raise ValueError(path)
        digest.update(data)
        packed=put(filename,data)
        writer.writerow([filename,len(data),len(packed),sha256(data).hexdigest(),sha256(packed).hexdigest()])
        raw+=len(data)
        compressed+=len(packed)
    if digest.hexdigest()!=meta['sha256'] or len(list(dest.glob('part-*.csv.gz')))!=count:
        raise ValueError(f'Invalid dataset {name}')
    put('checksums.csv',sums.getvalue().encode())
    put('manifest.csv',manifest.read_bytes())
    return name,count,raw,compressed

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--end',type=int,default=145,help='exclusive shard index')
    ap.add_argument('--jobs',type=int,default=3)
    ap.add_argument('--wait',action='store_true')
    args=ap.parse_args()
    if not (corpus.compressed_folder('soda-pilot').parents[1]/'.git').exists():
        raise SystemExit('Clone sop-llm-dataset first or set SOP_LLM_DATASET')
    names=['soda-pilot','soda-spacy-v1'] if args.start==0 else []
    names.extend(f'scale-soda-{i:04d}' for i in range(args.start,args.end))
    with ProcessPoolExecutor(args.jobs) as pool:
        pending=[]
        for name in names:
            path=corpus.folder(name)/'manifest.csv'
            while args.wait and not path.exists():
                while pending:print(*pending.pop(0).result(),flush=True)
                time.sleep(8)
            pending.append(pool.submit(transfer,name))
            if len(pending)>=args.jobs*2:print(*pending.pop(0).result(),flush=True)
        for job in pending:print(*job.result(),flush=True)
