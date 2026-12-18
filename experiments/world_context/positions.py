"""Decision lengths on every archived open and continuation session, including failed turns."""
from pathlib import Path
from math import ceil
import json,subprocess,sys
from curate import Edition
from metrics import save,OUT

data=Path('../sop-llm-dataset/dataset/assistant')


def distribution(values):
    v=sorted(values)
    if not v:return dict(n=0,over256=0)
    return dict(n=len(v),p50=v[ceil(len(v)*.5)-1],p95=v[ceil(len(v)*.95)-1],p99=v[ceil(len(v)*.99)-1],
                max=max(v),over256=sum(x>256 for x in v))


def exposure(rows):
    """Count a request once even if multiple choices exceed the window."""
    maxima={}
    for r in rows:
        key=r['source'],r['session'],r['turn']
        maxima[key]=max(maxima.get(key,0),r['positions'])
    return dict(turns=len(maxima),exceeds={k:sum(v>k for v in maxima.values())
                                           for k in (256,384,448,512,576)})


def measure(r,attempts):
    """One choose marker initially, then one per accepted call including rolled-back work."""
    public=r['public_context']
    assert public and public==attempts[0]['public_before']
    world,turn=public.split('\n@user channel.turn ',1)
    index=int(turn.split('index=',1)[1].split()[0])
    assert index%2==0 and f'@clock host.clock turn={index} ' in r['before']
    sizes=[]
    markers=1
    for a in attempts:
        assert a['public_before']==public
        sizes.append(len(public.split('\n'))+markers)
        if a['action']:
            assert not a['error'] and a['stop']=='false'
            markers+=1
            public+='\n'+a['action']
            if a['result']:public+='\n'+a['result']
        assert public==a['public_after']
    assert len(public.split('\n'))+markers==int(r['positions'])
    return dict(sizes=sizes,prior=index//2,state=len(world.split('\n')),limit=256)


def main():
    rows=[];sources=[];failed=checked=0
    with subprocess.Popen(['node',Path(__file__).with_suffix('.mjs')],text=True,
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as worker:
        # Freeze this cohort as the archive grows. Extra subscription runs
        # are separate measurements, never new rows in the historical report.
        modules=[f'{stem}-{i}' for stem,ids in [('continue-2',(0,2,4)),('open',range(5))] for i in ids]
        for suffix in modules:
            directory=data/f'simulated-conversation-human-{suffix}-v1'
            edition=Edition(directory)
            assert edition.info['purpose']=='training' and edition.info['positions']==256
            sources.append(edition.stamp)
            for meta,g in edition.sessions():
                for u in g['turns']:
                    r=u['row']
                    if not r['syntax']:
                        assert not u['attempts'] and r['reader_error']
                        failed+=1
                        continue
                    attempts=u['attempts']
                    y=measure(r,attempts)
                    if '--replay-all' in sys.argv or r['turn']=='0':
                        brief=[{k:a[k] for k in ('action','result','error','stop')} for a in attempts]
                        print(json.dumps(dict(attempts=brief,**{k:r[k] for k in (
                            'text','before','after','syntax','response','error','positions')})),file=worker.stdin,flush=True)
                        assert y==json.loads(worker.stdout.readline())
                        checked+=1
                    assert y['limit']==256 and y['sizes']
                    for j,(a,p) in enumerate(zip(attempts,y['sizes'],strict=True)):
                        rows.append(dict(source=directory.name,session=r['session'],turn=r['turn'],prior=y['prior'],
                            wires=y['state'],step=j,positions=p,over=p>256,stop=a['stop']=='true',
                            rejected=bool(a['error']),committed=not r['error']))
            print(directory.name,len(rows),checked,flush=True)
        worker.stdin.close()
        assert worker.wait()==0
    assert len(sources)==8
    summary={}
    for key,subset in [('all',rows),('ten_prior',[r for r in rows if r['prior']>=10]),
                       ('both',[r for r in rows if r['prior']>=10 and r['wires']>100])]:
        item=summary[key]=dict(turns=sum(r['step']==0 for r in subset),
            sessions=len({(r['session'],r['source']) for r in subset}),
            world=distribution([r['wires'] for r in subset if r['step']==0]),
            decisions=distribution([r['positions'] for r in subset]),
            committed=distribution([r['positions'] for r in subset if r['committed']]),
            every_request=exposure(subset),
            committed_requests=exposure(r for r in subset if r['committed']),
            by_step={k:distribution([r['positions'] for r in subset if r['step']==k])
                     for k in sorted({r['step'] for r in subset})})
        print(key,item['turns'],item['decisions'],item['committed_requests'])
    save('simulated-positions.csv',rows)
    (OUT/'simulated-positions.json').write_text(json.dumps(dict(reader_failures=failed,encoder_replays=checked,
        sources=sources,groups=summary),indent=2)+'\n')


if __name__=='__main__':main()
