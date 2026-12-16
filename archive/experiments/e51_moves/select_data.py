"""Compact reference-only social supervision, split by the normalized prompt."""
import csv,json,random,hashlib,gzip
from collections import Counter,defaultdict
from mine import ROOT,WORK,PRACTICE,norm,read

def corpus():
    for name in list(PRACTICE)+[f'scale-soda-{i:04}' for i in range(120)]:
        yield from read(name)


def split(key):
    return 'dev' if int(hashlib.sha256(key.encode()).hexdigest()[:8],16)%20==0 else 'train'


def select():
    allowed={r['group'] for r in csv.DictReader((ROOT/'phrases.csv').read_text().splitlines())}
    with (ROOT.parent/'e17_review/holdout.csv').open() as f:
        exclude={norm(r['user']) for r in csv.DictReader(f)}
    for fname in ('e30_review/scenarios.csv','e13_dialogue/cases.csv','e14_pairs/cases.csv','e16_transfer/cases.csv'):
        with (ROOT.parent/fname).open() as f:
            exclude.update(norm(r.get('opening') or r['user']) for r in csv.DictReader(f))
    # A frequent reply cannot swamp every other response type.
    seen=set()
    counts=Counter()
    rejected=Counter()
    selected=defaultdict(list)
    rng=random.Random(517)
    for row in corpus():
        mod,uid,n,label,text,previous,response,circuits=row
        key=norm(text)
        if not key or key in exclude or label not in allowed:
            rejected['excluded']+=1
            continue
        if (key,label) in seen:
            rejected['repeat']+=1
            continue
        seen.add((key,label))
        bucket=(split(key),'practice' if mod in PRACTICE else 'soda',label)
        counts[bucket]+=1
        keep=selected[bucket]
        limit=12000 if bucket[0]=='train' else 500
        if len(keep)<limit:
            keep.append(row)
        else:
            i=rng.randrange(counts[bucket])
            if i<limit:
                keep[i]=row
    result={}
    for s in ('train','dev'):
        totals=Counter()
        by_source=Counter()
        rows=[r for k,part in sorted(selected.items()) if k[0]==s for r in part]
        rng.shuffle(rows)
        with gzip.open(WORK/(s+'.csv.gz'),'wt',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            for row in rows:
                totals[row[3]]+=1
                by_source['practice' if row[0] in PRACTICE else 'soda']+=1
                writer.writerow(row)
        result[s]=dict(n=len(rows),source=by_source,labels=totals,distinct_prompts=len({norm(r[4]) for r in rows}))
        print(s,len(rows),by_source,flush=True)
    result['excluded']=rejected
    (ROOT/'selection.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    select()
