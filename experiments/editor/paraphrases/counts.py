"""Publishable counters from cached responses, checked batches and executed rows. No requests to model providers."""
from collections import Counter
import sqlite3
from gateway import HOME,read,request,json
from pathlib import Path
def counts():
    base=json.loads((HOME/'groups.json').read_text())
    jobs={}
    for f in HOME.glob('*.id'):
        j=json.loads(f.read_text())
        with request.urlopen('http://127.0.0.1:18080/v1/control/jobs/'+j['id'],timeout=5) as r:
            x=json.load(r)
        assert x['purpose']=='sop:editor-wording'
        jobs[x['id']]=dict(name=x['name'],state=x['state'],**{k:x['stats'][k] for k in ['requests','errors','cacheHits','usd']})
    providers=Counter()
    entries=Counter()
    for f in (HOME/'candidates').glob('*.gz'):
        c=read(f)
        providers[c['engine']]+=1
        s=HOME/'checked'/f.name
        check=read(s) if s.exists() else None
        for row in c['rows']:
            entries['filtered_phrases']+=len(row['text'])
            if check and row['text']:
                entries['screened_phrases']+=len(row['text'])
                entries['rejected_by_reviewer']+=len(check['verdicts'][row['id']])
    cx=sqlite3.connect('file:'+str(HOME/'index.sqlite')+'?mode=ro',uri=True,timeout=30)
    dist=dict(cx.execute('select n,count(*) from (select idx,count(*) n from distinct_good group by idx) group by n'))
    totals=sum(k*v for k,v in dist.items())
    sources=dict(cx.execute('select source,count(*) from distinct_good group by source'))
    assert sum(sources.values())>=totals
    return dict(dataset=base['dataset'],source_turns=base['train'],source_groups=base['groups'],
                writer_batches=providers,phrases=entries,screened_batches=len(list((HOME/'checked').glob('*.gz'))),
                USD_reported_by_pworker=round(sum(j['usd'] for j in jobs.values()),6),requests=sum(j['requests'] for j in jobs.values()),
                verified_at_least_one=sum(dist.values()),verified_ten_plus=sum(n for k,n in dist.items() if k>=10),
                executed_alternatives=totals,source_distribution=sources,variants_per_source_turn=dist,jobs=jobs)
if __name__=='__main__':
    out=counts()
    (HOME/'progress.json').write_text(json.dumps(out,indent=2)+'\n')
    for k in ['jobs','variants_per_source_turn','source_distribution','dataset']:out.pop(k)
    print(json.dumps(out))
