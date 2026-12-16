"""Dataset publication helpers. One row is one physical line even for circuits."""
import csv,gzip,hashlib,io,os
from pathlib import Path

def publish(name, header, rows):
    base=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'/name
    manifest=Path('dataset')/name
    base.mkdir(parents=True,exist_ok=True)
    manifest.mkdir(parents=True,exist_ok=True)
    def encode(items):
        buf=io.StringIO(newline='')
        csv.writer(buf,lineterminator='\n').writerows(items)
        data=buf.getvalue().encode()
        if data.count(b'\n')!=len(items) or b'\r' in data or len(items)>1000:
            raise ValueError('invalid physical line count')
        return data
    def write(file,data):
        packed=gzip.compress(data,mtime=0)
        if file.exists() and gzip.decompress(file.read_bytes())!=data:
            raise ValueError(f'change requires a new version for {file}')
        if not file.exists():
            file.write_bytes(packed)
        assert gzip.decompress(file.read_bytes())==data
    entries=[['part','records','sha256_uncompressed']]
    for n in range(0,len(rows),999):
        batch=rows[n:n+999]
        assert all(len(row)==len(header) for row in batch)
        raw=encode([header,*batch])
        file=f'part-{n//999:05}.csv.gz'
        write(base/file,raw)
        entries.append([file,len(batch),hashlib.sha256(raw).hexdigest()])
    assert len(entries)>1
    raw=encode(entries)
    write(base/'manifest.csv.gz',raw)
    (manifest/'manifest.csv').write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()
