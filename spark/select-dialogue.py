"""Collect concise assistant conversations from pinned local SmolTalk files, excluding previous source rows."""
from pathlib import Path
import json
import os
import pyarrow.parquet as pq

base = Path(os.environ.get('WIREVM_DATA', '../external-data/wirevm'))
seen = set()
out = (base / 'everyday.jsonl').open('w')
for i, path in enumerate(sorted(base.glob('train-?????-of-00004.parquet'))):
    offset = 0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=4096):
        for item in batch.to_pylist():
            offset += 1
            if (not i and offset <= 2000) or item['source'] != 'everyday-conversations':
                continue
            turns = [dict(role=t['role'], text=t['content'].strip()) for t in item['messages']]
            key = ' '.join(t['text'] for t in turns)
            if key in seen or len(turns) < 2 or any(t['role'] != ['user','assistant'][n%2] for n,t in enumerate(turns)):
                continue
            seen.add(key)
            out.write(json.dumps(dict(turns=turns))+'\n')
out.close()
print(len(seen))
