"""Score frozen role checkpoints against both native and shipped baselines on matched sessions."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from queue import SimpleQueue
import json,os,subprocess,sys
from metrics import ROOT,OUT,read,sha
from evaluate import tests
from measure import interval,key,population_hash,read as trace
from score_roles import candidate,control

here=Path(__file__).parent
base=ROOT.parent/'role-observations/twice-731'
published={'toolVSS':'growth','wireVSS':'steps'}


def evaluate(spec,groups,workers):
    slots=SimpleQueue()
    def process(job):
        panel,batch=job
        proc=slots.get()
        try:
            print(json.dumps(dict(panel=panel,groups=batch)),file=proc.stdin,flush=True)
            return panel,batch,json.loads(proc.stdout.readline())
        finally:
            slots.put(proc)
    with ExitStack() as resources:
        pool=[]
        for _ in range(workers):
            proc=resources.enter_context(subprocess.Popen(
                ['node','--v8-pool-size=1',here/'role_checkpoint.mjs',json.dumps(spec)],
                text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE))
            pool.append(proc)
            slots.put(proc)
        with ThreadPoolExecutor(workers) as exe:
            for panel,batch,values in exe.map(process,groups):
                for group,hits in zip(batch,values,strict=True):
                    if panel:
                        assert len(hits)==12
                        yield dict(session=group['key'],turn=group['side'],domain='paired',ok=all(hits))
                    else:
                        for r,(ok,social,content) in zip(group,hits,strict=True):
                            if r.get('example')=='context':continue
                            yield dict(source=r.get('source'),session=r['session'],turn=r['turn'],
                                       ok=ok,social=social,content=content)
        for p in pool:
            p.stdin.close()
            assert p.wait()==0


def check(mode):
    root=base/('roles-twice-'+mode)
    candidate_spec=candidate(root/'1/model.zip',read(root/'1/training.json'),'dev')
    with (root/'1/development.jsonl').open() as f:
        seen=0
        for r in evaluate(candidate_spec,[next(tests('typed','dev'))],1):
            expected=json.loads(next(f))
            assert all(expected[k]==v for k,v in r.items())
            seen+=1
    assert seen
    print(mode,seen,'identical dev results')


def report(mode):
    root=base/('roles-twice-'+mode)
    selection=read(root/'selected.json')
    k=selection['selected']
    assert selection['model']==root.name
    assert k==len(selection['curve'])-1==selection['curve'].index(max(selection['curve']))+1
    for i,score in enumerate(selection['curve'],1):
        assert read(root/str(i)/'development.json')['groups']['all']['success']==score
    best=root/str(k)
    record=read(best/'training.json')
    assert record['archive']==selection['archive']
    spec=candidate(best/'model.zip',record,'test')
    report=dict(mode=mode,selected=k,curve=selection['curve'],archive=record['archive'],
                implementation={name:sha(here/name) for name in ('role_checkpoint.py','role_checkpoint.mjs')},
                public=published[mode],dataset=spec['dataset'])
    result=root/'selected-test.jsonl'
    if not result.exists():
        with result.with_suffix('.partial').open('w') as f:
            for i,r in enumerate(evaluate(spec,tests('typed','test'),int(os.getenv('EVALUATORS','6'))),1):
                f.write(json.dumps(r,separators=(',',':'))+'\n')
                if i%4000==0:print(mode,i,flush=True)
            assert i==30364+240
        result.with_suffix('.partial').replace(result)
        (root/'selected-test.meta').write_text(json.dumps([report,sha(result)]))
    assert read(root/'selected-test.meta')==[report,sha(result)]
    current=ROOT/'runs'/mode/published[mode]/'5'
    for split in ('dev','test'):
        dev=split=='dev'
        compare=control(mode)[0]/'development.jsonl' if dev else ROOT.parent/'final-731'/f'twice-{mode}-test.jsonl'
        live=current/('development.jsonl' if dev else 'test.jsonl')
        proposed=best/'development.jsonl' if dev else result
        assert sha(proposed)==(read(best/'development.json')['trace'] if dev else read(root/'selected-test.meta')[1])
        if dev:
            # control() verified the pinned native dev log. Later continuations
            # publish both trace hashes in the paired report.
            assert sha(live)==read(OUT/f'paired-growth-{mode}-dev.json')['trace_sha256'][int(mode=='toolVSS')]
        else:
            assert all(sha(p)==read(p.with_suffix('.json'))['trace'] for p in (compare,live))
        counts=defaultdict(Counter)
        sessions=defaultdict(lambda:defaultdict(lambda:[0,0,0]))
        with proposed.open() as file:
            for a,b,c in zip(trace(compare,split),trace(live,split),map(json.loads,file),strict=True):
                assert key(a)==key(b)==key(c) and a['domain']==b['domain']
                domain=a['domain']
                labels=[domain]
                if domain!='paired':
                    assert a['gold_calls']==b['gold_calls']
                    if dev:assert a['ok']==c['control']
                    op=a['gold_calls'][0]['type']
                    assert c['social']==(len(a['gold_calls'])==1 and op=='tool.dialog-reply')
                    labels.extend(['all',op])
                    if domain!='supplement':labels.extend(['ordinary','social' if c['social'] else 'without_catalog'])
                for group in labels:
                    A,B,C=a['ok'],b['ok'],c['ok']
                    counts[group].update(n=1,native=int(A),public=int(B),candidate=int(C),
                        wins=int(C and not A),losses=int(A and not C),
                        wins_public=int(C and not B),losses_public=int(B and not C))
                    if domain!='paired':counts[group].update(content=int(c['content']))
                    d=sessions[group][key(a)[:2]]
                    d[0]+=int(C)-int(A)
                    d[1]+=int(C)-int(B)
                    d[2]+=1
        assert counts['all']['n']==(20604 if dev else 30364)
        if dev:assert counts['all']['candidate']==max(selection['curve'])
        else:assert counts['paired']['n']==240 and counts['ordinary']['n']==28972
        for group,rows in sessions.items():
            if group.startswith('tool.'):continue
            for label,i in [('native',0),('public',1)]:
                counts[group]['ci95_'+label]=interval((row[i],row[2]) for row in rows.values())
        report[split]=dict(population=population_hash(split),traces=list(map(sha,(compare,live,proposed))),groups=counts)
    (OUT/f'roles-{mode}.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    assert __debug__ and sys.argv[1] in published
    if sys.argv[2:]==['--check']:check(sys.argv[1])
    else:
        assert not sys.argv[2:]
        report(sys.argv[1])
