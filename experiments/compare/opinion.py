"""Fit the consultation rule on development effects, freeze, then run the two policies independently."""
import json,os,time,subprocess
from concurrent.futures import ThreadPoolExecutor
from threading import local
from itertools import groupby
from pathlib import Path
from hashlib import sha256
import numpy as np
from evaluate import tests, HERE, DEST

CONTROL=Path(os.environ['CONTROL']).resolve()
WORKERS=int(os.getenv('WORKERS','8'))
FOLDER=DEST/'opinion'
FOLDER.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text())
def write(p,r):
    tmp=p.with_suffix('.new')
    tmp.write_text(json.dumps(r,indent=2)+'\n')
    tmp.replace(p)

def measure(split,gate):
    channel=local()
    children=[]
    def connect():
        child=subprocess.Popen(['node',str(HERE/'opinion.mjs'),str(CONTROL),json.dumps(gate)],
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        children.append(child)
        channel.child=child
    def submit(group):
        c=channel.child
        c.stdin.write(json.dumps(group,ensure_ascii=False).encode()+b'\n')
        c.stdin.flush()
        line=c.stdout.readline()
        if not line:raise RuntimeError('Scorer stopped')
        return json.loads(line)
    begin=time.monotonic()
    rows=[]
    try:
        with ThreadPoolExecutor(WORKERS,initializer=connect) as pool:
            tasks=(g for panel,g in tests('typed',split) if not panel)
            for i,b in enumerate(pool.map(submit,tasks)):
                rows.extend(b)
                if not i%200:print(split,i,len(rows),round(time.monotonic()-begin),flush=True)
    finally:
        for c in children:c.stdin.close()
        for c in children:c.wait()
    assert all(p.returncode==0 for p in children)
    write(FOLDER/(split+'-rows.json'),rows)
    return rows

def fit(rows,kind):
    best=(0,0)
    rule=None
    for relative in (False,True):
        choices=[]
        for s in rows:
            for r in s:
                d=r.get('dispute')
                if not d or d[0]!=kind:continue
                _,w,t=d
                score=(w/(w+t) if w+t else 1) if relative else w
                choices.append((score,r['tool']-r['wire']))
        n=gain=0
        for key,g in groupby(sorted(choices),key=lambda item:item[0]):
            for _,point in g:
                n+=1
                gain+=point
            if (gain,-n)>best:
                rule=dict(relative=relative,max=key,calibration_switches=n,estimated_gain=gain)
                best=(gain,-n)
    return rule

def summary(sessions,include):
    sessions=[[r for r in s if include(r)] for s in sessions]
    sessions=[s for s in sessions if s]
    rows=[r for s in sessions for r in s]
    report=dict(count=len(rows),sessions=len(sessions),control=sum(r['base'] for r in rows),
        joint=sum(r['chosen'] for r in rows),disputed=sum('dispute' in r for r in rows),
        eligible_rescues=sum(not r['wire'] and r['tool'] for r in rows),
        eligible_harms=sum(r['wire'] and not r['tool'] for r in rows),
        switches=sum(r['use'] for r in rows),fixed=sum(not r['base'] and r['chosen'] for r in rows),
        broken=sum(r['base'] and not r['chosen'] for r in rows))
    diff=np.array([sum(r['chosen']-r['base'] for r in s) for s in sessions])
    n=np.array(list(map(len,sessions)))
    rng=np.random.default_rng(731)
    ratios=[]
    for _ in range(100):
        sample=rng.integers(0,len(n),size=(100,len(n)))
        ratios.extend((100*diff[sample].sum(1)/n[sample].sum(1)).tolist())
    report.update(delta_pp=100*(report['joint']-report['control'])/len(rows),
                  session_bootstrap_95_pp=np.percentile(ratios,[2.5,97.5]).tolist())
    return report

def run():
    files=read(CONTROL/'preview/manifest.json')['files']
    weights={m:files['typed-'+m+'.zip'] for m in ('toolVSS','wireVSS')}
    for m,h in weights.items():
        assert h==read(HERE/'results/continued'/('typed-'+m+'-test.json'))['sha256']
    dev=measure('dev',None)
    baseline=summary(dev,lambda _:True)
    assert baseline['count']==20604 and baseline['control']==read(HERE/'results/typed-wireVSS-pass3-dev.json')['scores']['all']['success']
    rule={k:fit(dev,k) for k in ['op','argument']}
    report=dict(weights=weights,dev=baseline,gate=rule)
    write(FOLDER/'frozen.json',report)
    print('frozen',report,flush=True)
    test=measure('test',read(FOLDER/'frozen.json')['gate'])
    for key,flag in [('ordinary',False),('supplements',True)]:
        r=summary(test,lambda row:row['extra']==flag)
        ref=read(HERE/'results/continued/typed-wireVSS-test.json')['scores'][key]
        assert r['count']==ref['total'] and r['control']==ref['success']
        report[key]=r
    print(report,flush=True)
    write(FOLDER/'comparison.json',report)
if __name__=='__main__':run()
