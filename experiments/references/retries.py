"""Offline development replay of evidence eligibility and executor-accepted argument tuples."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from threading import local
from pathlib import Path
import json,os,subprocess,sys
from measure import OUT,selected,tests,save,key,read,digest,interval,population_hash

def replay(spec,workers,keep=None):
    channel=local()
    children=[]
    def init():
        channel.node=subprocess.Popen(['node',str(OUT.parent/'retries.mjs'),json.dumps(spec)],
                                      stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        children.append(channel.node)
    def run(groups):
        p=channel.node
        p.stdin.write(json.dumps(groups).encode()+b'\n')
        p.stdin.flush()
        return json.loads(p.stdout.readline())
    try:
        with ThreadPoolExecutor(workers,initializer=init) as pool:
            batches=([g for g in groups if keep is None or key(g[0])[:2] in keep] for _,groups in tests('typed','dev'))
            for chunk in pool.map(run,filter(bool,batches)):
                yield from chunk
    finally:
        for p in children:p.stdin.close()
        for p in children:assert p.wait()==0

def check(stem):
    spec,folder=selected(stem)
    trace=folder/'development.jsonl'
    totals=defaultdict(lambda:defaultdict(Counter))
    delta=defaultdict(lambda:defaultdict(lambda:[0,0]))
    rows=zip(read(trace),replay(spec,int(os.getenv('WORKERS','6'))),strict=True)
    for n,(ref,row) in enumerate(rows,1):
        for k in ('calls','ok','error'):assert row[k]==ref[k],(key(ref),k)
        a,b=row['arms']
        for label,base,candidate in [('proof',row,a),('tuples',a,b),('both',row,b)]:
            d=int(candidate['ok'])-int(base['ok'])
            for domain in ('all',ref['domain']):
                c=totals[label][domain]
                c.update(total=1,base=int(base['ok']),candidate=int(candidate['ok']),wins=int(d>0),losses=int(d<0),
                         filtered=int(any(e['filtered'] for e in candidate['changed'])),
                         fallback=int(any(e['rank']>1 for e in candidate['changed'])),
                         rejected=int(candidate['rejected']))
                pair=delta[label,domain][key(ref)[:2]]
                pair[0]+=d
                pair[1]+=1
        if n%5000==0:print(stem,n,flush=True)
    assert n==20604
    for (label,domain),pairs in delta.items():
        c=totals[label][domain]
        c['points']=round(100*(c['wins']-c['losses'])/c['total'],3)
        c['ci95']=interval(pairs.values())
    print(stem,totals['both']['all'],flush=True)
    save(OUT/(stem+'-retries.json'),dict(archive=spec['sha256'],trace=digest(trace),population=population_hash('dev'),
         proof=digest(Path('worlds/frames/arguments.json')),results=totals))

if __name__=='__main__':
    for stem in sys.argv[1:]:check(stem)
