"""Select complete short first exchanges from pinned local SmolTalk shards for the scale comparison."""
from collections import Counter
import json
import os
from pathlib import Path
import random
import re
import pyarrow.parquet as pq

root=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))
categories={'smol-magpie-ultra-short':'advice','openhermes-50k':'questions',
            'explore-instruct-rewrite':'rephrase','smol-contraints':'constraints'}
rows={s:[] for s in categories.values()}
seen=set()
for i,path in enumerate(sorted(root.glob('train-?????-of-00004.parquet'))):
    offset=0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=4096):
        for obj in batch.to_pylist():
            offset+=1
            if (not i and offset<=2000) or obj['source'] not in categories:
                continue
            ts=obj['messages']
            if len(ts)<2 or [t['role'] for t in ts[:2]]!=['user','assistant']:
                continue
            category=categories[obj['source']]
            q,a=[' '.join(t['content'].split()) for t in ts[:2]]
            if not 3<=len(q.split())<=70 or not 1<=len(a.split())<=110:
                continue
            if q.casefold() in seen or re.search(r'[{}*#|\\`]|https?://|\[INST\]|\b(?:jailbreak|ignore previous|roleplay|role.play|pretend|act as|as an ai|chatgpt)\b',q+' '+a,re.I):
                continue
            if sum(c.isalpha() for c in a)<3 or any(ord(c)>8300 for c in q+a):
                continue
            seen.add(q.casefold())
            rows[category].append(dict(turns=[dict(role='user',text=q),dict(role='assistant',text=a)]))
for name,seq in rows.items():
    random.Random(804).shuffle(seq)
    with (root/('instruct-'+name+'.jsonl')).open('w') as f:
        for row in seq:
            f.write(json.dumps(row)+'\n')
    print(name,len(seq),sum(len(t['text'].split()) for r in seq for t in r['turns']))
