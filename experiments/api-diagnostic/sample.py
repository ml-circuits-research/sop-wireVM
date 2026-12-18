"""Choose complete development sessions by stable salted hashes. No scores are read."""
from collections import Counter
from hashlib import sha256
from itertools import chain
from pathlib import Path
import json,os,sys
from domains import category
from evaluate import tests

def digest(item):
    return sha256(json.dumps(item,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def fixture():
    groups={}
    for panel,sections in tests('typed','dev'):
        assert not panel
        for g in sections:
            ident=digest(['api-development',g[0]['source'],g[0]['session']])
            assert ident not in groups
            strata=set()
            for r in g:
                assert r.get('example')!='context' and r['split']=='dev'
                source=r['source']
                task=r.get('module') or category(r)[1]
                r['family']=task
                r['domain']=r.get('module') or ('catalog' if task=='dialog-reply' else category(r)[0])
                strata.update([('source',source),('task',task)])
            groups[ident]=g,strata
    return groups

def select(edition):
    groups=fixture()
    strata=sorted(set().union(*(x[1] for x in groups.values())))
    # Price sample uses disjoint one-turn requests and a follow-up.
    budget=[]
    for tag in ('draw','catalog','knowledge','dialog'):
        budget.append(min(k for k,(g,_) in groups.items() if g[0]['domain']==tag and len(g)==1))
    budget.append(min(k for k,(g,_) in groups.items() if len(g)==2))
    if edition=='cost':
        ids=budget
    else:
        ids=[]
        pools={s:[k for k,(g,classes) in groups.items() if s in classes and k not in budget] for s in strata}
        if edition=='compact':
            # Cover every first operation and source. Prefer whole short sessions
            # so both vendors can afford the same panel with and without history.
            missing=set(strata)
            while missing:
                picks=set().union(*(pools[s] for s in missing))
                best=min(picks,key=lambda k:(-len(groups[k][1]&missing)/len(groups[k][0]), k))
                ids.append(best)
                missing-=groups[best][1]
        for replication in range(0 if edition=='compact' else int(edition)):
            for s in sorted(strata,key=lambda s:(len(pools[s]),s)):
                if sum(s in groups[k][1] for k in ids)>replication:continue
                ids.append(min(k for k in pools[s] if k not in ids))
        assert set(strata)==set().union(*(groups[k][1] for k in ids)) and not set(ids)&set(budget)
    selected=[dict(uid=k,turns=groups[k][0]) for k in ids]
    rows=list(chain.from_iterable(x['turns'] for x in selected))
    base=Path(os.environ['R'])/'api'/edition
    base.mkdir(exist_ok=True,parents=True)
    meta=dict(split='dev',salt='api-development',sample=edition,sha256=digest(selected),
              sessions=len(ids),turns=len(rows),tasks=Counter(r['family'] for r in rows),
              sources=Counter(r['source'] for r in rows),domains=Counter(r['domain'] for r in rows),ids=ids)
    for filename,data in [('groups',selected),('manifest',meta)]:
        path=base/(filename+'.json')
        if path.exists():assert json.loads(path.read_text())==data
        else:path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(edition,len(ids),len(rows),len(meta['tasks']),len(meta['sources']),meta['domains'],meta['sha256'])
if __name__=='__main__':
    for arg in sys.argv[1:]:select(arg)
