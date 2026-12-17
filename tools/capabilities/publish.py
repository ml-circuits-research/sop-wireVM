"""Pack only replayable recipes. No precomputed session, prompt or model response enters the data."""
import csv, gzip, json, sys, io
from collections import defaultdict, Counter
from pathlib import Path
from circuits.edition import line,digest
from gemma_data import worker_codec,LIMITS

def write(part,out,records):
    target=out/part
    target.mkdir(exist_ok=True,parents=True)
    codec=worker_codec()
    columns='split session turn op text syntax calls expected'.split()
    manifest=[line('split path rows sha256 schema menu'.split())]
    maxima=Counter()
    counts=Counter()
    rows=defaultdict(list)
    for row in records:
        split=row['split']
        counts[split+'.'+row['op']]+=1
        for k in ('calls','board','observed'):
            if k not in row:continue
            encoded=codec.encode(row[k])
            if k=='calls' and codec.decode(encoded)!=row[k]:raise ValueError(row[k])
            size=len(encoded)+1
            maxima[k]=max(maxima[k],size)
            limit=LIMITS['programTokens'] if k=='calls' else LIMITS['languageTokens']-LIMITS['programTokens']
            counts[k+'.overflow']+=int(size>limit)
        maxima['positions']=max(maxima['positions'],row['positions'])
        counts['positions.overflow']+=int(row['positions']>LIMITS['positions'])
        family=rows[split]
        if not family or row['turn']==0 and len(family[-1])>=950:family.append([])
        family[-1].append(line(row[k] for k in columns))
        counts[split+'.sessions']+=int(row['turn']==0)
        counts[split+'.turns']+=1
    for split,groups in sorted(rows.items()):
        for i,group in enumerate(groups):
            if len(group)>999:raise ValueError('Split the session group')
            raw=line(columns)+b''.join(group)
            name=f'{split}-{i:03}.csv.gz'
            with gzip.GzipFile(filename='',fileobj=(target/name).open('wb'),mode='wb',mtime=0) as stream:stream.write(raw)
            manifest.append(line([split,name,len(group),digest(raw),row['schema'],row['menu']]))
    body=b''.join(manifest)
    (target/'manifest.csv').write_bytes(body)
    report=dict(counts=counts,maximum=maxima,manifest=digest(body),limits=LIMITS)
    print(json.dumps(report,sort_keys=True,indent=2))
if __name__=='__main__':write(sys.argv[1],Path(sys.argv[2]),map(json.loads,sys.stdin))
