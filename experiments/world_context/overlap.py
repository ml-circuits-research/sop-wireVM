"""Exact question reuse across prior worlds, training split only."""
from collections import Counter
from pathlib import Path
import os, json, gzip

root=Path(os.environ['WORKDIR'])
queries={k:rows for k,rows in json.loads((root/'panel.json').read_bytes()).items()}
supervised={a['text'] for pairs in queries.values() for a,b in pairs}
seen=Counter()
with gzip.open(root/'train.jsonl.gz','rb') as f:
    for line in f:
        for r in json.loads(line):
            if r['example']!='context' and r['text'] in supervised:
                assert r['split']=='train'
                seen[r['text']]+=1
for key,rows in queries.items():
    found=[a for a,b in rows if seen[a['text']]]
    ids=[i for i,(a,b) in enumerate(rows) if seen[a["text"]]]
    (root/(key+"-seen.json")).write_text(json.dumps(ids))
    print(key,len(found),len(set(a['text'] for a in found)),'repeated in common train')
    print(Counter(a['calls'].split()[1] for a,b in rows))
