"""Pack only replayable recipes. No precomputed session, prompt or model response enters the data."""
import gzip, json, sys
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
    fields=Counter()
    signatures=set()
    for row in records:
        signatures.add((row['schema'],row['menu']))
        stats=row.get('stats',{})
        if stats:
            key=stats['field']
            fields[key+'.total']+=1
            fields[key+'.matched']+=int(stats['hit'])
            fields[key+'.additional']+=stats['other']
            counts['form.'+stats['basis']]+=1
            counts['more']+=int(stats['more'])
            maxima['records']=max(maxima['records'],int(stats['records']))
            maxima['facts']=max(maxima['facts'],int(stats['facts']))
        split=row['split']
        counts[split+'.'+row['op']]+=1
        for k in ('calls','board','search','observed'):
            if k not in row:continue
            encoded=codec.encode(row[k])
            if k=='calls' and codec.decode(encoded)!=row[k]:raise ValueError(row[k])
            size=len(encoded)+1
            maxima[k]=max(maxima[k],size)
            limit=LIMITS['programTokens'] if k=='calls' else LIMITS['languageTokens']-LIMITS['programTokens']
            counts[k+'.overflow']+=int(size>limit)
            if k in ('search','observed'):counts[k+'.over_full_window']+=int(size>LIMITS['languageTokens'])
        maxima['positions']=max(maxima['positions'],row['positions'])
        counts['positions.overflow']+=int(row['positions']>LIMITS['positions'])
        family=rows[split]
        if not family or row['turn']==0 and len(family[-1])>=950:family.append([])
        family[-1].append(line(row[k] for k in columns))
        counts[split+'.sessions']+=int(row['turn']==0)
        counts[split+'.turns']+=1
    if len(signatures)!=1:raise ValueError('Mixed contracts')
    for split,groups in sorted(rows.items()):
        for i,group in enumerate(groups):
            if len(group)>999:raise ValueError('Split the session group')
            raw=line(columns)+b''.join(group)
            name=f'{split}-{i:03}.csv.gz'
            with (target/name).open('wb') as destination:
                with gzip.GzipFile(filename='',fileobj=destination,mode='wb',mtime=0) as stream:stream.write(raw)
            manifest.append(line([split,name,len(group),digest(raw),row['schema'],row['menu']]))
    body=b''.join(manifest)
    (target/'manifest.csv').write_bytes(body)
    report=dict(counts=counts,maximum=maxima,manifest=digest(body),limits=LIMITS)
    if fields:report['fields']=fields
    print(json.dumps(report,sort_keys=True,indent=2))
    return report
if __name__=='__main__':write(sys.argv[1],Path(sys.argv[2]),map(json.loads,sys.stdin))
