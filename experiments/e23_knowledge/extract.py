"""Local English sources. Keep raw records and the unfiltered pool outside repositories."""
import os,re,json,gzip
from pathlib import Path
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
work=base/'e23'
work.mkdir(exist_ok=True)
def links():
    with gzip.open(base.parent/'conceptnet-5.7/conceptnet-assertions-5.7.0.csv.gz','rb') as f,(work/'edges.jsonl').open('w') as out:
        for raw in f:
            if b'\t/c/en/' not in raw or b'\t/r/' not in raw:continue
            uri,rel,src,dst,meta=raw.decode().split('\t')
            if rel not in ('/r/IsA','/r/HasA','/r/AtLocation','/r/PartOf','/r/UsedFor','/r/CapableOf','/r/HasProperty','/r/MadeOf'):continue
            if not src.startswith('/c/en/') or not dst.startswith('/c/en/'):continue
            a,b=[t.split('/')[3].replace('_',' ') for t in (src,dst)]
            if not re.fullmatch('[a-z]{3,18}',a) or not re.fullmatch('[a-z]+( [a-z]+){0,3}',b):continue
            d=json.loads(meta)
            if d['weight']<1 or 'surfaceText' not in d:continue
            out.write(json.dumps([rel[3:],a,b,d['surfaceText'],d['weight'],uri,d['license'],d['dataset']])+'\n')
def wiki():
    import pyarrow.parquet as pq
    file=base.parent/'simplewiki-2023-11-01/simplewiki-20231101-train-00000-of-00001.parquet'
    with (work/'leads.jsonl').open('w') as out:
        for batch in pq.ParquetFile(file).iter_batches(512):
            for row in batch.to_pylist():
                name=row['title']
                if not re.fullmatch('[A-Z][a-z]{2,15}( [a-z]{2,15})?',name):continue
                text=re.sub(r'\s+',' ',re.sub(r'\([^()]*\)','',row['text'].split('\n')[0])).replace(' ,',',').strip()
                s=text.split('. ')[0].rstrip('.')+'.'
                if not 4<=len(s.split())<=18 or not re.fullmatch("[A-Za-z ,'-]+[a-z]\\.",s):continue
                if not s.lower().startswith((name.lower()+' ','a '+name.lower()+' ','an '+name.lower()+' ','the '+name.lower()+' ')):continue
                out.write(json.dumps([name,s,row['url'],row['id']])+'\n')
if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:dict(wiki=wiki,links=links)[name]()
