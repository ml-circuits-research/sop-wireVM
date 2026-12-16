"""Word counts by source from all local pinned training inputs."""
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import pyarrow.parquet as pq

base=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))
stats=defaultdict(Counter)
for path in sorted(base.glob('train*.parquet')):
    kind='soda' if path.name=='train.parquet' else ('stories' if '00004-' in path.name else 'assistant')
    columns={'soda':['dialogue'],'stories':['text'],'assistant':['messages','source']}[kind]
    for b in pq.ParquetFile(path).iter_batches(columns=columns,batch_size=2048):
        for r in b.to_pylist():
            row=stats[r.get('source',kind)]
            if kind=='assistant':
                ts=[(t['role'],t['content']) for t in r['messages']]
            elif kind=='stories':
                ts=[('story',r['text'])]
            else:
                ts=[('speaker',t) for t in r['dialogue']]
            row['items']+=1
            row['turns']+=len(ts)
            for role,text in ts:
                n=len(text.split())
                row['words']+=n
                row[role+'_words']+=n
                if role=='assistant':
                    row['answers']+=1
                    row['short_answers']+=n<=80
                    row['short_words']+=n if n<=80 else 0
    print(path.name,flush=True,file=__import__('sys').stderr)
print(json.dumps(stats,indent=2))
