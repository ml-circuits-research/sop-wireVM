"""Keep external corpora in source storage and materialize only alignment indexes here."""
from pathlib import Path
from collections import Counter
import csv,gzip,hashlib,io,json,os,sys,time
from wirevm import reading,textdata

HERE=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('E80','../external-data/wirevm/e80'))
SOURCE=Path(os.environ.get('COQA_ROOT','../external-data/coqa'))
REVISION='0d9e9952f1ef6e5415492d3d84b5873259137e3c'
SHA=dict(train='4272ee344ef27112c50237a1ae3b1c90e65e11a101d6874b2f57e4c08d147135',
         validation='d66f4811dd137818923a3db7a629ce3cf9e73977b5e2541471311c1566bf349f')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def rows(split):
    import pyarrow.parquet as pq
    p=SOURCE/(split+'.parquet')
    if not p.is_file():
        from urllib.request import urlopen
        p.parent.mkdir(parents=True,exist_ok=True)
        url=f'https://huggingface.co/datasets/stanfordnlp/coqa/resolve/{REVISION}/data/{split}-00000-of-00001.parquet'
        with urlopen(url,timeout=90) as stream:
            b=stream.read()
        assert digest(b)==SHA[split]
        p.write_bytes(b)
    assert digest(p.read_bytes())==SHA[split]
    return pq.read_table(p).to_pylist()


def sentences(story):
    # Keep offsets into the original text. Bound a reader input even in unpunctuated passages.
    import re
    for segment in textdata.sentences(story):
        words=list(re.finditer(r'\S+',segment))
        for i in range(0,len(words),55):
            chunk=segment[words[i].start():words[min(i+54,len(words)-1)].end()]
            yield chunk


def messages(row):
    yield from sentences(row['story'])
    yield from row['questions']


def prepare(split,strategy):
    ts=list(dict.fromkeys(t for row in rows(split) for t in messages(row)))
    reader=reading.Readings(strategy)
    print(split,strategy,len(ts),reader.cache_key,flush=True)
    missing=[t for t in ts if t not in reader.known]
    start=time.time()
    for i in range(0,len(missing),8192):
        block=missing[i:i+8192]
        reader.read(block,jobs=int(os.getenv('JOBS',14)),chunk=600)
        print(split,i+len(block),len(missing),round(time.time()-start,1),flush=True)
    counts=Counter()
    h=hashlib.sha256()
    out=CACHE/f'{strategy}-{split}'
    out.mkdir(parents=True,exist_ok=True)
    for i in range(0,len(ts),999):
        data=io.StringIO(newline='')
        w=csv.writer(data,lineterminator='\n')
        w.writerow(['text_sha','syntax'])
        for text in ts[i:i+999]:
            sop=reader.known[text] or ''
            w.writerow([digest(text.encode()),sop.replace('\n',' ')])
            counts['sentences']+=1
            counts['unread']+=int(not sop)
        raw=data.getvalue().encode()
        assert raw.count(b'\n')<=1000
        h.update(raw)
        (out/f'{i//999:05}.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
    record=dict(split=split,reader=reader.cache_key,source=SHA[split],counts=counts,syntax=h.hexdigest())
    (HERE/(out.name+'.json')).write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    for split in sys.argv[2:]:
        prepare(split,sys.argv[1])
