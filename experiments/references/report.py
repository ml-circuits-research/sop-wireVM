"""Per-request records stay external. Publish aggregate counts and sampled diagnostics."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import local
from pathlib import Path
from hashlib import sha256
import json,os,subprocess,sys
import numpy as np
from evaluate import tests,DEST,HERE
from domains import category
from extend import save
from recipes import reserved
R=Path(os.environ['R'])
BASE=DEST/'continued/verification/compare'
OUT=Path(__file__).parent/'results'

def stream(trial,split='dev',workers=10):
    channel=local()
    children=[]
    def init():
        channel.p=subprocess.Popen(['node',str(OUT.parent/'runner.mjs'),str(BASE),json.dumps(trial)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        children.append(channel.p)
    def work(item):
        panel,groups=item
        p=channel.p
        p.stdin.write(json.dumps(dict(panel=panel,groups=groups),ensure_ascii=False).encode()+b'\n')
        p.stdin.flush()
        raw=p.stdout.readline()
        if not raw:raise RuntimeError('Worker quit')
        return panel,groups,json.loads(raw)
    try:
        with ThreadPoolExecutor(workers,initializer=init) as pool:
            for panel,groups,values in pool.map(work,tests('typed',split)):
                for group,hits in zip(groups,values,strict=True):
                    if panel:
                        assert len(hits)==12
                        yield dict(domain='paired',ok=all(hits),session=group['key'],turn=group['side'])
                        continue
                    for r,h in zip(group,hits,strict=True):
                        if r.get('example')=='context':continue
                        yield dict(**h,source=r.get('source'),session=r['session'],turn=r['turn'],text=r['text'],
                            reserved=reserved(r),domain='supplement' if r.get('module') else category(r)[0])
    finally:
        for p in children:p.stdin.close()
        for p in children:assert p.wait()==0

def summarize(rows):
    groups={}
    indices=Counter()
    roles=Counter()
    elapsed=[]
    for r in rows:
        if r['domain']=='paired':
            c=groups.setdefault('paired',Counter())
            c['total']+=1
            c['success']+=int(r['ok'])
            continue
        first=r['first']
        elapsed.append(r['elapsed'])
        if first:
            i,reason,key=first
            indices[f'{i}/{reason}']+=1
            roles[key]+=1
        social=len(r['gold_calls'])==1 and r['gold_calls'][0]['type']=='tool.dialog-reply'
        keys=[r['domain'],'all','propagated_context' if r['altered'] else 'same_context']
        if r['domain']!='supplement':
            keys.extend(['ordinary','catalog' if social else 'without_catalog'])
        for k in r['reserved']:
            keys.extend([k,k+('/marked' if k in r['refs'] else '/unmarked')])
        for k in keys:
            c=groups.setdefault(k,Counter())
            c['total']+=1
            c['success']+=int(r['ok'])
            c['content']+=int(r['content'])
            c['clarified']+=int(r['asked'])
            c['rejected']+=int(bool(r['error']))
            if first:
                c['different']+=1
                c['different_success']+=int(r['ok'])
                c['different_content']+=int(r['content'])
                c['different_rejected']+=int(bool(r['error']))
                c['different_state_changed']+=int(not r['stateEqual'])
                c['different_late']+=int(first[0]>0)
            elif not r['ok']:c['identical_failed']+=1
    return dict(groups=groups,first_by_index=indices,first_by_role=roles,
                cpu_ms=dict(zip(('p50','p95'),np.percentile(elapsed,[50,95]))))

def published(mode,control):
    name='typed-'+mode
    manifest=json.loads((BASE/'preview/manifest.json').read_text())
    trial=next(i for i in manifest['items'] if i['name']==name)
    trial.update(path=str(BASE/'preview/build'/(name+'.zip')),sha256=manifest['files'][name+'.zip'],control=control)
    suffix=control or 'own'
    path=R/(mode+'-'+suffix+'.jsonl')
    with path.open('w') as f:
        for i,r in enumerate(stream(trial)):
            f.write(json.dumps(r,ensure_ascii=False)+'\n')
            if i%4000==0:print(mode,suffix,i,flush=True)
    with path.open() as f:report=summarize(map(json.loads,f))
    stats=report['groups']['all']
    assert stats['total']==20604
    if not control:assert stats['success']==json.loads((OUT/(name+'-development.json')).read_text())['scores']['all']['success']
    report.update(model=mode,sha256=trial['sha256'],split='dev',control=control)
    save(OUT/(name+'-'+suffix+'.json'),report)
    print(name,suffix,stats,flush=True)
if __name__=='__main__':
    for op in sys.argv[1:]:
        for mode in ['toolVSS','wireVSS']:published(mode,None if op=='own' else op)
