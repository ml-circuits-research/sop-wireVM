"""Read from the reserved Simple English Wikipedia split only."""
import csv,gzip,json,os
from pathlib import Path
import pyarrow.parquet as pq
from wirevm import corpus
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
work=base/'e32'
def articles(titles):
    expected={}
    for name in json.loads((root.parent/'e29_facts/counts.json').read_text()):
        for file in sorted(corpus.compressed_folder(name).glob('sources-*.csv.gz')):
            for r in csv.DictReader(gzip.open(file,'rt')):
                if r['title'] in titles and r['split']=='test':expected[r['title']]=r['page_id']
    assert set(titles)==set(expected)
    path=base.parent/'simplewiki-2023-11-01/simplewiki-20231101-train-00000-of-00001.parquet'
    found={}
    for batch in pq.ParquetFile(path).iter_batches(1024):
        for r in batch.to_pylist():
            if r['title'] in expected:
                assert str(r['id'])==expected[r['title']]
                found[r['title']]=r
    assert found.keys()==expected.keys()
    return found
