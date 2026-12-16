"""Freeze partitions by whole connected components, execute every retained turn and check SOP with sopworld."""
from itertools import groupby
from collections import defaultdict
from multiprocessing import get_context
import subprocess, sys
from traces import *
from mixed import original
from wirevm.tools.editor import perception
from experiments.e37_planning.export import publish

MODULES = ('original','varied','speech','generated','webmeet','mixed')
def sources():
    for module in MODULES:
        for row in original(module):
            yield row

def identity(r):
    return r['source']+'/'+r['session']

def partition():
    roots={}
    def root(k):
        if k not in roots:
            roots[k]=k
        while roots[k]!=k:
            roots[k]=roots[roots[k]]
            k=roots[k]
        return k
    def join(a,b):
        a,b=root(a),root(b)
        if a!=b:
            roots[max(a,b)]=min(a,b)
    panel=set()
    for r in csv.DictReader((HERE.parent/'diagram_dialogue/wording-test.csv').open()):
        panel.update(normalized(r[k]) for k in ('text','reply') if r[k])
    for table in ('test','webmeet'):
        for r in records('toolVSS/diagram-dialogue-v1/'+table):
            panel.update(normalized(r[k]) for k in ('text','reply') if r[k])
    repeated=Counter(identity(r) for r in original("speech"))
    skipped={k for k,n in repeated.items() if n>1}
    totals=Counter()
    cache=[]
    for r in sources():
        u=identity(r)
        norm=normalized(r['text'])
        if norm in panel or not norm or reserved(r['text']):
            skipped.add(u)
            continue
        cache.append((u,norm))
        join(u,'word/'+norm)
        if r['source'] in ('soda','practice'):
            join(u,'conversation/'+r['session'].rsplit(':',1)[0])
        if r['source'] in ('original','varied','interruptions'):
            join(u,'family/'+r['session'].removeprefix('varied-').split('+')[0])
    sizes=Counter(root(u) for u,n in cache if u not in skipped)
    splits={}
    for u,n in cache:
        if u in skipped: continue
        k=root(u)
        val=int(digest('partition.731.'+k)[:8],16)%100
        splits[u]='train' if sizes[k]>500 or val>=8 else 'test' if val<4 else 'dev'
    print('excluded sessions',len(skipped),'largest components',sizes.most_common(4),flush=True)
    return splits

def validate_chunk(args):
    index,episodes=args
    counter=Counter()
    with (WORK/f'batch-{index}.sop').open('w') as output:
        print(single(PUBLIC),file=output)
        for rows in episodes:
            s=restore(rows[0]['state'])
            for i,row in enumerate(rows):
                assert i==int(row['turn'])
                s,vm=replay(s,row)
                assert single(vm.messages)==row["input"]
                line=single((*vm.state,*vm.messages,*vm.events))
                print(line,file=output)
                counter['turns']+=1
                counter['calls']+=len(parse(row['calls']))
                counter['multiple']+=len(parse(row['calls']))>1
                counter['edits']+=vm.scene!=vm.before.scene
                counter['speech']+=bool(vm.reply_syntax)
    path=WORK/f'batch-{index}.sop'
    with path.open() as f:
        run=subprocess.run(['node',str(HERE/'validate.mjs')],stdin=f,capture_output=True,text=True)
        if run.returncode:
            raise ValueError(str(index)+' '+run.stdout[-200:]+' '+run.stderr[:900])
    path.unlink()
    return counter

def validate(data):
    pieces=[[] for _ in range(12)]
    for i,group in enumerate(data):
        pieces[i%len(pieces)].append(group)
    global PARTS
    PARTS=pieces
    total=Counter()
    with get_context('fork').Pool(len(pieces)) as pool:
        for stats in pool.imap_unordered(worker,range(len(pieces))):
            total.update(stats)
            print(total,flush=True)
    return total

def worker(i):
    return validate_chunk((i,PARTS[i]))

def freeze():
    splits=partition()
    modules=defaultdict(list)
    counts=Counter()
    distinct={}
    episodes=[]
    found=set()
    for uid,it in groupby(sources(),key=identity):
        if uid not in splits:
            continue
        if uid in found:
            raise ValueError('duplicate session '+uid)
        found.add(uid)
        ep=list(it)
        episodes.append(ep)
        split=splits[uid]
        domain=ep[0]['source']
        counts[split+'.sessions']+=1
        for row in ep:
            row['split']=split
            row['input']=single(perception(row['syntax'],int(row['turn'])*2))
            norm=normalized(row['text'])
            assert distinct.setdefault(norm,split)==split
            counts[split+'.turns']+=1
            modules[domain].append(list(row.values()))
    print(counts,Counter(distinct.values()),flush=True)
    stats=validate(episodes)
    commits={}
    for domain,rows in sorted(modules.items()):
        commits[domain]=publish(SPACE+'/'+domain,[*HEADER,'input'],rows)
    public=publish(SPACE+'/public',['wire'],[[str(w)] for w in PUBLIC])
    print('Published',commits,flush=True)
    report={'counts':counts,'distinct':Counter(distinct.values()),'replayed':stats,'manifests':commits,'public':public,
            'by_source':{k:Counter(r[0] for r in v) for k,v in modules.items()},
            'build':{n:json.loads((WORK/(n+'.counts')).read_text()) for n in MODULES}}
    (HERE/'dataset.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':
    freeze()
