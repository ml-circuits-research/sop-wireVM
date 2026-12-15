"""Assess coverage before deciding whether to make any of these candidate actions executable by the policy."""
import csv,gzip,json
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus,parse
from wirevm.tools import detail
from wirevm.converse import open_chat
from mine_forms import ROOT,WORK

def collect(i):
    patterns={r['key']:r for r in csv.DictReader((ROOT/'frames.csv').open())}
    totals=Counter()
    rows=[]
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        for n,(x,y) in enumerate(zip(ts,ts[1:])):
            if x['role']==y['role']:
                continue
            totals['pairs']+=1
            t,sop=x['texts'][-1],x['circuits'][-1]
            if not sop or not t.startswith(('I ',"I'")) or 'form=declarative' not in sop:
                continue
            argument=detail.argument(parse(sop))
            if not argument:
                continue
            totals['single_argument']+=1
            key,value,clause,obj=argument
            if key in patterns:
                r=patterns[key]
                phrasing=r['pattern'].format(value)
                prior=any(phrasing in turn['texts'] for turn in ts[:n] if turn['role']==y['role'])
                rows.append((r['id'],i,uid,n,t,value,phrasing,phrasing in y['texts'],prior))
    return totals,rows


def run():
    totals=Counter()
    matches=[]
    with ProcessPoolExecutor(9) as pool:
        for t,rows in pool.map(collect,range(120,145)):
            totals.update(t)
            matches.extend(rows)
    print('candidates',totals,len(matches),flush=True)
    vocab=defaultdict(set)
    for r in csv.DictReader((WORK/'evidence.csv').open()):
        vocab[r['frame']].add(r['value'].lower())
    bot=open_chat('models/toolVSS-e48.zip',strategy='toolVSS')
    bot.reader.read(sorted({x[6] for x in matches}),jobs=8,chunk=120)
    results=defaultdict(Counter)
    distinct=defaultdict(set)
    with gzip.open(WORK/'matches.csv.gz','wt') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['frame','module','uid','turn','user','value','candidate','exact','repeated','unseen','certified'])
        for k,i,uid,n,t,value,candidate,exact,prior in matches:
            unseen=value.lower() not in vocab[k]
            surface=bot.surfaces.get(candidate)
            ok=bool(surface and surface['output']==candidate and detail.bind(candidate,parse(surface['sop']),value))
            counts=results[k]
            counts['triggered']+=1
            counts['unseen']+=int(unseen)
            counts['certified']+=int(ok)
            counts['certified_unseen']+=int(ok and unseen)
            counts['exact_observed']+=int(exact)
            counts['previously_said']+=int(prior)
            if ok:
                distinct[k].add(candidate)
            w.writerow([k,i,uid,n,t,value,candidate,int(exact),int(prior),int(unseen),int(ok)])
    for k,count in results.items():
        count['distinct_certified']=len(distinct[k])
    totals.update(triggered=len(matches),certified=sum(c['certified'] for c in results.values()))
    report=dict(counts=totals,frames=results)
    (ROOT/'held.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    run()
