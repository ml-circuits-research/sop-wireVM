"""Evaluate frozen archives using the actual JS executor. No fit or selection here."""
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import json,os,sys,time
import numpy as np
from report import R,OUT,BASE,stream,summarize,save,tests,DEST

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def published(mode='wireVSS'):
    name='typed-'+mode
    manifest=json.loads((BASE/'preview/manifest.json').read_text())
    item=next(i for i in manifest['items'] if i['name']==name)
    return dict(variant='control',dataset=item['dataset'],path=str(BASE/'preview/build'/(name+'.zip')),
                sha256=manifest['files'][name+'.zip'])

def selected(stem,seed=731):
    folder=R/f'seed-{seed}'/stem
    s=json.loads((folder/'selected.json').read_text())
    assert s['model']==stem and s['selected']==len(s['curve'])-1==s['curve'].index(max(s['curve']))+1
    root=folder/str(s['selected'])
    return dict(variant=s['spec']['variant'],dataset=digest(DEST/'typed/menu.json'),
                path=str(root/'model.zip'),sha256=s['archive']),root

def key(r):
    return (r.get('source'),r['session'],r['turn'])

@lru_cache(None)
def population(split):
    ordered=[]
    for panel,groups in tests('typed',split):
        for g in groups:
            if panel:
                ordered.append((None,g['key'],g['side'],None))
            else:
                ordered.extend((*key(r),r['text']) for r in g if r.get('example')!='context')
    assert len(set(k[:3] for k in ordered))==len(ordered)
    if split=='dev':assert len(ordered)==20604
    return ordered

def read(path,split='dev'):
    with path.open() as f:
        for expected,line in zip(population(split),f,strict=True):
            r=json.loads(line)
            assert (*key(r),r.get('text'))==expected
            yield r

def trial_run(folder,name,trial,split='dev',workers=6):
    folder.mkdir(exist_ok=True,parents=True)
    trace=folder/(name+'.jsonl')
    meta=folder/(name+'.json')
    spec=dict(archive=trial['sha256'],dataset=trial['dataset'],split=split,workers=workers,
              variant=trial['variant'],control=trial.get('control'),alpha=trial.get('alpha',0),
              implementation={p:digest(OUT.parent/p) for p in ('propagation.mjs','network.mjs','runner.mjs','report.py','space.mjs','positions.mjs','symbols.mjs')})
    if meta.exists():
        r=json.loads(meta.read_text())
        assert all(r[k]==v for k,v in spec.items()) and digest(trace)==r['trace']
        return trace
    assert digest(Path(trial['path']))==trial['sha256']
    t=time.monotonic()
    pending=trace.with_suffix('.partial')
    print('start',name,split,flush=True)
    with pending.open('w') as f:
        for i,row in enumerate(stream(trial,split,workers),1):
            f.write(json.dumps(row,ensure_ascii=False)+'\n')
            if i%5000==0:print('processed',name,i,round(time.monotonic()-t),flush=True)
    result=summarize(read(pending,split))
    assert result['groups']['ordinary']['total']==(19703 if split=='dev' else 28972)
    if split=='test':assert result['groups']['paired']['total']==240
    pending.replace(trace)
    save(meta,dict(**spec,**result,trace=digest(trace)))
    print('finished',name,result['groups']['all']['success'],round(time.monotonic()-t),flush=True)
    return trace

def interval(values):
    # Draw whole sessions, grouping identical (wins minus losses, size) for speed.
    freq=Counter(map(tuple,values))
    grid=np.asarray(list(freq),dtype=np.int64)
    p=np.array(list(freq.values()))/sum(freq.values())
    samples=np.random.default_rng(731).multinomial(sum(freq.values()),p,10000)@grid
    return np.round(np.percentile(100*samples[:,0]/samples[:,1],[2.5,97.5]),3).tolist()

def population_hash(split):
    return sha256(json.dumps(population(split),separators=(',',':')).encode()).hexdigest()

def paired(base,candidate,split='dev',identity=False):
    counts=defaultdict(Counter)
    sessions=defaultdict(lambda:defaultdict(lambda:[0,0]))
    examples=defaultdict(list)
    for a,b in zip(read(base,split),read(candidate,split),strict=True):
        assert a['domain']==b['domain'] and key(a)==key(b)
        if identity:
            assert {k:v for k,v in a.items() if k!='elapsed'}=={k:v for k,v in b.items() if k!='elapsed'},key(a)
        delta=int(b['ok'])-int(a['ok'])
        parts=['paired'] if a['domain']=='paired' else [a['domain'],'all']
        if a['domain'] in ('draw','dialog'):parts.append('ordinary')
        for d in parts:
            c=counts[d]
            c['base']+=int(a['ok'])
            c['candidate']+=int(b['ok'])
            c['total']+=1
            c['wins']+=int(delta>0)
            c['losses']+=int(delta<0)
            item=sessions[d][key(a)[:2]]
            item[0]+=delta
            item[1]+=1
        if delta and a['domain'] in ['draw','dialog']:
            label='fixed' if delta>0 else 'regressed'
            if len(examples[label])<3 and not a['altered'] and not b['altered']:
                examples[label].append(dict(key=key(a),request=a['text'],before=a['response'],after=b['response'],expected=a['gold_response'],before_first=a['first'],after_first=b['first']))
    out={}
    for d,c in counts.items():
        out[d]=dict(c,sessions=len(sessions[d]),points=round(100*(c['wins']-c['losses'])/c['total'],3),
                    ci95=interval(sessions[d].values()))
    return dict(groups=out,examples=examples,split=split,population=population_hash(split),
                trace_sha256=[digest(base),digest(candidate)])

def recirculate():
    folder=R/'recirculation'
    out={}
    for factor in (0,.02,.05):
        name='alpha-'+str(factor)
        trace=trial_run(folder,name,dict(published(),alpha=factor),workers=int(os.getenv('MEASURE_CPU','6')))
        v=json.loads(trace.with_suffix('.json').read_text())
        out[name]=dict(summary=v,comparison=paired(R/'wireVSS-own.jsonl',trace,identity=factor==0))
        print(name,out[name]['comparison']['groups']['all'],flush=True)
    save(OUT/'recirculation.json',out)
if __name__=='__main__' and sys.argv[1:]==['recirculate']:recirculate()
