"""Recreate complete development sessions and only the requested ordinary pick contexts."""
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
from evaluate import tests

out = Path(os.environ['R'])/'turn-audit'
out.mkdir(exist_ok=True)
for split in ['dev', 'test']:
    path = out/(split + '.jsonl.gz')
    sessions = rows = picks = total = 0
    with gzip.GzipFile(filename=str(path), mode='wb', mtime=0) as stream:
        for panel, groups in tests('typed',split):
            if panel: # Excludes the separate 240-dialogue panel.
                break
            for group in groups:
                choices = sum('tool.dialog-pick ' in r['calls'] for r in group if r.get('example')!='context')
                total += sum(r.get('example')!='context' for r in group)
                if split=='test' and (not choices or group[0].get('module')):
                    continue
                sessions += 1
                rows += len(group)
                picks += choices
                payload = [{k:v for k,v in r.items() if k in (
                    'source','session','turn','split','example','module','text','syntax',
                    'calls','initial_world','expected')} for r in group]
                stream.write((json.dumps(payload, ensure_ascii=False, separators=(',',':'))+'\n').encode())
    print(split, dict(rows=rows,picks=picks,total=total,sessions=sessions,sha256=sha256(path.read_bytes()).hexdigest()), flush=True)
    if split=='dev':assert rows==total==20604
    if split=='test':assert picks==120
