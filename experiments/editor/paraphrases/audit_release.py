"""Round trip a released range from just the two Git repositories through complete sessions."""
from collections import Counter,defaultdict
from multiprocessing import get_context
import sys
from training import *

def worker(item):
    base,versions=item
    counts=Counter()
    for number,edits in versions.items():
        result=rerender(base,edits)
        for i,row in edits.items():
            assert (result[i]['text'],result[i]['syntax'])==(row['text'],row['syntax'])
            assert row['writer']!=row['reviewer']
        counts['altered_turns']+=len(edits)
        counts['rendered_episodes']+=1
        counts['all_turns_with_context']+=len(result)
    return counts

def verify(jobs):
    edits=defaultdict(dict)
    source=Counter()
    seen=set()
    for r in alternatives():
        key=r['source'],r['session']
        i=int(r['turn'])
        v=int(r['variant'])
        group=edits[key].setdefault(v,{})
        k=(key,i,normalized(r['text']))
        assert k not in seen and i not in group
        seen.add(k)
        group[i]=r
        source[key[0]]+=1
    def inputs():
        for base in episodes(('train',)):
            rows=edits.pop((base[0]['source'],base[0]['session']),None)
            if rows:yield base,rows
    count=Counter()
    with get_context('fork').Pool(jobs) as p:
        for stats in p.imap_unordered(worker,inputs(),chunksize=64):
            count.update(stats)
    assert not edits and count['altered_turns']==len(seen)
    report=dict(base=fingerprint(),index=sha256(INDEX.read_bytes()).hexdigest(),
                executions=count,by_source=source)
    (INDEX.parent/'verified.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(report)

if __name__=='__main__':verify(int(sys.argv[1]))
