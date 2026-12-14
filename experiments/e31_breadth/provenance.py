"""Pin the source paragraph independently of the normalized definition used as an answer."""
import json,re,hashlib
import pyarrow.parquet as pq
from select_wiki import base,root,work,digest
from concurrent.futures import ProcessPoolExecutor

def locate(pair):
    name,checksum=pair
    path=base.parent/'enwiki-2023-11-01'/name
    with path.open('rb') as f:
        h=hashlib.sha256()
        while block:=f.read(2**20):h.update(block)
    assert h.hexdigest()==checksum
    result={}
    row=0
    for batch in pq.ParquetFile(path).iter_batches(1024):
        for r in batch.to_pylist():
            page=str(r['id'])
            if page in chosen:
                t,a,url=chosen[page]
                assert r['title']==t and url==r['url'] and page not in result
                lead=r['text'].split('\n',1)[0]
                s=lead
                for _ in range(3):s=re.sub(r'\([^()]*\)','',s)
                assert ' '.join(s.split()).replace(' ,',',').split('. ')[0].rstrip('.')+'.'==a
                result[page]=[name,row,0,len(lead),digest(lead),digest(a)]
            row+=1
    print(name,len(result),flush=True)
    return result

def run():
    claims={}
    shards=json.loads((root/'shards.json').read_text())
    import multiprocessing
    with ProcessPoolExecutor(3,mp_context=multiprocessing.get_context("fork")) as pool:
        for rows in pool.map(locate,shards.items()):
            assert not rows.keys() & claims.keys()
            claims.update(rows)
    assert set(claims)==set(chosen)
    (work/'provenance.json').write_text(json.dumps(claims))
    print(len(claims),flush=True)

if __name__=='__main__':
    chosen={str(s[0]):(t,a,s[1]) for _,t,a,s,_ in json.loads((work/'candidates.json').read_text())}
    run()
