"""Cache valid original head and tail readings once, with no dependence on corpus labels."""
from pathlib import Path
import hashlib,json,os
from time import monotonic
import pyarrow.parquet as pq
from wirevm.reading import Readings

ROOT=Path(__file__).parent
BASE=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
SRC=BASE/'train.parquet'
WORK=BASE/'e54'
OFFSET=20000


def verify():
    sha=hashlib.file_digest(SRC.open('rb'),'sha256').hexdigest()
    assert sha==json.loads((ROOT.parent/'e17_review/rebuild.json').read_text())['source_sha256']
    return sha


def run():
    start=monotonic()
    print(verify(),flush=True)
    raw=pq.read_table(SRC,columns=['head','tail']).slice(OFFSET)
    texts=sorted({s for k in ('head','tail') for s in raw[k].to_pylist() if s and s.strip()})
    reader=Readings('spacy-direct')
    assert reader.cache_key=='spacy-direct-en_core_web_lg'
    print(reader.cache_key,len(texts),len(reader.known),flush=True)
    for i in range(0,len(texts),180000):
        reader.read(texts[i:i+180000],jobs=15,chunk=12000)
        print(len(reader.known),round(monotonic()-start,1),flush=True)


if __name__=='__main__':
    run()
