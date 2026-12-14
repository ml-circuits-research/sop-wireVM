"""Cold regeneration from a pinned Parquet source in an isolated directory, without a reader cache."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import json,os,runpy,sys
from wirevm import corpus
root=Path(__file__).parent
data=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm')).resolve()

def main(index,jobs):
    name=f'scale-soda-{index:04d}'
    source=corpus.folder(name)
    original=corpus.parts(name)
    assert original
    reader=runpy.run_path('spark/scale-data.py')
    with TemporaryDirectory(dir=data) as work:
        tmp=Path(work)
        os.environ.update(WIREVM_CACHE=str(tmp/'cache'),WIREVM_DATA=str(tmp),WIREVM_READER='spacy-direct',SOP_NLU_SYNTAX_MODEL='en_core_web_lg')
        corpus.ROOT=tmp/'dataset'
        begin=monotonic()
        rows,words=next(v for i,v in enumerate(reader['split']('soda',1000000)) if i==index)
        path=tmp/(name+'.jsonl')
        with path.open('w') as f:
            for row in rows:f.write(json.dumps(row)+'\n')
        t=monotonic()
        corpus.build(path,name,'CC-BY-4.0',None,jobs)
        elapsed=monotonic()-t
        dest=corpus.folder(name)
        assert dest!=source
        matches=raw_bytes=0
        for p in original:
            with corpus.open_part(p) as f:data=f.read()
            matches+=(dest/p.name.removesuffix('.gz')).read_bytes()==data
            raw_bytes+=len(data)
        meta=dict(source_sha256=sha256((data/'train.parquet').read_bytes()).hexdigest(),
            name=name,jobs=jobs,items=len(rows),words=words,parts=len(original),identical_parts=matches,
            original_bytes=raw_bytes,split_seconds=round(t-begin,2),
            conversion_seconds=round(elapsed,2),manifest_equal=(dest/'manifest.csv').read_bytes()==(source/'manifest.csv').read_bytes())
        print(meta,flush=True)
        (root/'rebuild.json').write_text(json.dumps(meta,indent=2)+'\n')
        assert meta['manifest_equal'] and matches==len(original)==len(list(dest.glob('part-*.csv')))
if __name__=='__main__':main(int(sys.argv[1]),int(sys.argv[2]))
