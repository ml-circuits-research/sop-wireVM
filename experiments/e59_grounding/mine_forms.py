"""Bind one and the same nominal in input and response, then count independent sources and values."""
from collections import defaultdict,Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv,gzip,json
from wirevm import corpus,parse
from wirevm.tools import detail
from experiments.e38_dialogue.mine import shape
from examples import exclude,norm

ROOT=Path(__file__).parent
WORK=Path('../external-data/wirevm/e59')


def scan(i):
    mod=f'scale-soda-{i:04}'
    blocked=exclude()
    candidates={(row[1],int(row[2])) for row in csv.reader(gzip.open(WORK/(mod+'.csv.gz'),'rt')) if row[6]}
    counts=Counter()
    matches=[]
    for uid,split,ts in corpus.load(mod):
        if split!='train':
            continue
        for n,(x,y) in enumerate(zip(ts,ts[1:])):
            if (uid,n) not in candidates or norm(x['text']) in blocked:
                continue
            match=detail.argument(parse(x['circuits'][-1]))
            if not match:
                continue
            counts['typed_argument']+=1
            key,name,clause,obj=match
            for j,(t,sop) in enumerate(zip(y['texts'],y['circuits'])):
                if not sop or len(t)>78 or '{' in t or '}' in t:
                    continue
                frame=detail.bind(t,parse(sop),name)
                if not frame:
                    continue
                matches.append([key,frame,shape(sop).replace('\n',' '),name,i,uid,n,j])
                break
    return counts,matches


def run():
    groups=defaultdict(list)
    totals=Counter()
    with ProcessPoolExecutor(11) as pool:
        for c,rows in pool.map(scan,range(120)):
            totals.update(c)
            totals['linked']+=len(rows)
            for row in rows:
                groups[tuple(row[:3])].append(row[3:])
    totals['unique_patterns']=len(groups)
    kept=[]
    sources=[]
    ranked=[]
    for key,rows in groups.items():
        n=len({r[2] for r in rows})
        values=len({r[0].casefold() for r in rows})
        if n>=10 and values>=5:
            ranked.append((n,values,key))
    totals['supported_patterns']=len(ranked)
    seen=set()
    for n,v,key in sorted(ranked,reverse=True):
        if key[0] in seen:
            continue
        seen.add(key[0])
        kept.append([len(kept),*key,n,v])
        sources.extend([[len(kept)-1,*r] for r in groups[key]])
    for file,header,rows in [('frames',['id','key','pattern','graph','sources','values'],kept),
                             ('evidence',['frame','value','module','uid','turn','sentence'],sources)]:
        with (WORK/(file+'.csv')).open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(header)
            w.writerows(rows)
    if (ROOT/'frames.csv').exists() and (ROOT/'frames.csv').read_bytes()!=(WORK/'frames.csv').read_bytes():
        raise ValueError('Mined forms differ from the archived candidates')
    totals.update(keys=len(kept),source_turns=len(sources))
    (ROOT/'mining.json').write_text(json.dumps(totals,indent=2)+'\n')
    print(totals,flush=True)


if __name__=='__main__':
    run()
