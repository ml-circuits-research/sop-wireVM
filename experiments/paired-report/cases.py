"""Read simulated turns only, with the edition's uncompressed checksums."""
from pathlib import Path
import csv,gzip,hashlib,io,json

base=Path('../sop-llm-dataset/dataset/assistant/simulated-conversation-human-terra-sol-v1')
def unpack(v):
    return v.replace('%0D','\r').replace('%0A','\n').replace('%25','%')
def turns():
    for p in csv.DictReader((base/'manifest.csv').read_text().splitlines()):
        if not p['part'].startswith('turns/'):continue
        data=gzip.decompress((base/p['part']).read_bytes())
        assert hashlib.sha256(data).hexdigest()==p['sha256']
        rows=list(csv.DictReader(io.StringIO(data.decode())))
        assert len(rows)==int(p['rows'])
        for row in rows:
            yield {k:unpack(row[k]) for k in ('session','turn','before','text','syntax','program','response','after')}

if __name__=='__main__':
    print(json.dumps(list(turns())))
