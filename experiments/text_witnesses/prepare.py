"""Prepare current spaCy syntax only on training surfaces in the study's external cache."""
import json
from pathlib import Path
from random import Random
from prefixes import source, read, Readings, sha

if __name__ == '__main__':
    _,ds=source('train')
    texts=sorted({s for _,turns in ds for s,_ in turns})
    Random(3101).shuffle(texts)
    reader=Readings('spacy-direct')
    reader.read(texts, jobs=16, chunk=4000)
    syntax, meta=read(ds)
    assert meta['surfaces']==len(texts)
    meta['parser_sha256']=sha(Path('../soplang-nlu/strategies/neural-dependencies/worker.py').read_bytes())
    Path(__file__).with_name('train.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta)
