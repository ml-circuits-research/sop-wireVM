"""Shard a reviewed canonical CSV into a new directory. Never overwrite a published edition."""
import csv
from collections import defaultdict,Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
from circuits.edition import FIELDS,INDEX,contracts,digest,line,SPLITS,groups


def publish(path,root):
    root.mkdir(exist_ok=False)
    schema,menu=contracts()
    buffers=defaultdict(list)
    index=[]
    counts=Counter()
    shards=Counter()
    body=sha256(line(FIELDS))
    def flush(key):
        source,split=key
        folder=root/source/split
        folder.mkdir(parents=True,exist_ok=True)
        part=f'{shards[key]:05}.csv.gz'
        data=line(FIELDS)+b''.join(buffers[key])
        (folder/part).write_bytes(gzip.compress(data,mtime=0,compresslevel=5))
        index.append([source,split,part,len(buffers[key]),digest(data),schema,menu])
        buffers[key].clear()
        shards[key]+=1
    with gzip.open(path,'rt',newline='') as raw:
        rows=csv.DictReader(raw)
        if rows.fieldnames!=FIELDS:raise ValueError('Expected canonical recipe columns')
        for i,row in enumerate(rows):
            source,split=row['source'],row['split']
            if (None in row or row['order']!=str(i) or not source.replace('-','').isalnum()
                    or split not in SPLITS or not all(row[k] for k in ('text','calls','syntax','session'))):
                raise ValueError(f'Invalid recipe at {i}')
            data=line(row[name] for name in FIELDS)
            body.update(data)
            k=source,split
            buffers[k].append(data)
            if len(buffers[k])==999:flush(k)
            counts[split]+=1
    for key in buffers:
        if buffers[key]:flush(key)
    if set(counts)!=set(SPLITS):raise ValueError('Missing split')
    data=line(INDEX)+b''.join(map(line,sorted(index)))
    (root/'manifest.csv').write_bytes(data)
    info=dict(rows=counts,manifest=digest(data),stream=body.hexdigest(),schema=schema,menu=menu)
    print(info,flush=True)
    (root/'edition.json').write_text(json.dumps(info,indent=2)+'\n')
    for group in groups(SPLITS,root):
        for row in group:
            if row['example'] not in ('alternative','base','context'):
                raise ValueError('Unexpected use of recipe')
    return info


if __name__=='__main__':
    publish(Path(sys.argv[1]),Path(sys.argv[2]))
