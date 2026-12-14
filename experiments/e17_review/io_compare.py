"""Compare warm sequential corpus reads of identical SODA CSV and gzip records."""
from pathlib import Path
from unittest.mock import patch
import gzip,json,statistics,time,tempfile
from wirevm import corpus
root=Path(__file__).parent
name='scale-soda-0032'
parts=sorted(corpus.folder(name).glob('part-*.csv'))
archived=sorted(corpus.compressed_folder(name).glob('part-*.csv.gz'))
tmp=tempfile.TemporaryDirectory()
if not parts:
    for p in archived:
        dest=Path(tmp.name)/p.stem
        dest.write_bytes(gzip.decompress(p.read_bytes()))
        parts.append(dest)
assert parts and len(parts)==len(archived)
rows={}
for key,paths in [('csv',parts),('gzip',archived)]:
    rows[key]=dict(bytes=sum(p.stat().st_size for p in paths),seconds=[])
for order in (['csv','gzip'],['gzip','csv'],['csv','gzip']):
    for k in order:
        paths=parts if k=='csv' else archived
        with patch.object(corpus,'parts',return_value=paths):
            t=time.monotonic()
            count=sum(1 for _ in corpus.load(name))
            rows[k]['seconds'].append(round(time.monotonic()-t,4))
            rows[k]['items']=count
assert rows['csv']['items']==rows['gzip']['items']
for row in rows.values():row['median']=statistics.median(row['seconds'])
print(rows)
(root/'io.json').write_text(json.dumps(dict(name=name,**rows),indent=2)+'\n')
