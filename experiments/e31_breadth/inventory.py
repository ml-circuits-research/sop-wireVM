"""Count examples, actual target texts and turns after the context limit, including repeated phrasings."""
import sys
if '--final' in sys.argv:
    from mix import f,final as root,json
else:
    from combined import f,root,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256

def count(name):
    replies=set()
    stats=Counter()
    for _,ts in f.rows(name):
        while len(ts)>2 and sum(map(f.positions,ts[:-1]))+1>88:ts=ts[2:]
        stats['pairs_'+str(len(ts)//2)]+=1
        stats.update(items=1,turns=len(ts),prior_pairs=len(ts)//2-1,multi=int(len(ts)>2))
        replies.add(sha256(' '.join(ts[-1]['texts']).encode()).digest())
    return name,stats,replies
if __name__=='__main__':
    manifest=json.loads((root/'sources.json').read_text())
    buckets={'knowledge':Counter(),'conversation':Counter()}
    sets={k:set() for k in buckets}
    modules={}
    with ProcessPoolExecutor(3) as pool:
        for name,c,answers in pool.map(count,manifest):
            key='conversation' if name in f.social else 'knowledge'
            assert c['items']==manifest[name]['items']
            buckets[key].update(c)
            sets[key].update(answers)
            modules[name]=dict(c,distinct=len(answers))
    for k in buckets:buckets[k]['distinct']=len(sets[k])
    print(buckets,flush=True)
    (root/'inventory.json').write_text(json.dumps(dict(groups=buckets,modules=modules),indent=2)+'\n')
