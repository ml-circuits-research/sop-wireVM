"""Score the release weights with self-generated history. No supplied intermediate states."""
import subprocess,sys,time,socket,urllib.request
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import wait,FIRST_COMPLETED
from contextlib import contextmanager
from threading import local
from recipes import *
from itertools import islice
from contextlib import ExitStack

def tests(arm,split='test'):
    assert split in ('dev','test')
    data=episodes((split,))
    if split=='dev':data=(g for g in data if not any(map(reserved,g)))
    yield from ((False,g) for g in batches_of_sessions(data,20))
    if arm!='baseline':
        menu=json.loads((DEST/arm/'menu.json').read_text())
        it=supplements(menu['stamps'],(split,))
        while chunk:=list(islice(it,8)):yield False,chunk
    if split=='dev':return
    with (DEST/'paired.jsonl').open() as f:
        while chunk:=list(islice(f,2)):yield True,[json.loads(s) for s in chunk]

@contextmanager
def server(arm,workers):
    cli=Path(os.environ.get('LLAMA_CPP','../local-llm/llama.cpp'))/'build/bin/llama-server'
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=str(s.getsockname()[1])
    os.environ['INFERENCE_PORT']=port
    info=json.loads((DEST/'preview/build/gemma/model.json').read_text())
    path=DEST/arm/info['gguf']
    assert sha256(path.read_bytes()).hexdigest()==info['sha256']
    width=info['limits']['languageTokens']
    assert width==4096
    args=[str(cli),'-m',str(path),'--host','127.0.0.1','--port',port,'-np',str(workers),
          '-c',str(workers*width),'--kv-unified-per-slot',str(width),'--no-context-shift',
          '-ngl','99','-fa','on','--no-warmup','--no-webui','-b','2048','-ub','1024']
    with (DEST/'llama.log').open('w') as stream,subprocess.Popen(args,stdout=stream,stderr=stream) as p:
        try:
            for _ in range(120):
                if p.poll() is not None:raise RuntimeError('Check llama.log')
                try:
                    with urllib.request.urlopen('http://127.0.0.1:'+port+'/health',timeout=2) as response:
                        if response.status==200:break
                except OSError:time.sleep(1)
            else:raise TimeoutError
            yield
        finally:p.terminate()

def evaluate(name,workers,trial=None):
    launch=time.monotonic()
    manifest=json.loads((DEST/'preview/manifest.json').read_text())
    entry=trial or next(x for x in manifest['items'] if x['name']==name)
    split='dev' if trial and not trial.get('test') else 'test'
    arm=entry['arm']
    models=[]
    channel=local()
    def attach():
        child=subprocess.Popen(['node',str(HERE/'test-runner.mjs'),str(DEST),name,json.dumps(trial)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        models.append(child)
        channel.child=child
    def work(panel,groups):
        child=channel.child
        child.stdin.write(json.dumps(dict(panel=panel,groups=groups),ensure_ascii=False).encode()+b'\n')
        child.stdin.flush()
        output=child.stdout.readline()
        if not output:raise RuntimeError('Test process exited')
        return panel,groups,json.loads(output)
    strata={}
    stats=Counter()
    wins=Counter()
    content=Counter()
    def record(k,v):
        stats[k]+=1
        wins[k]+=int(v)
    def add(batch):
        panel,groups,values=batch.result()
        for g,hits in zip(groups,values,strict=True):
            if panel:
                assert len(hits)==12
                record('dialogues',all(hits))
                content['dialogues']+=int(all(hits))
                continue
            for r,values in zip(g,hits,strict=True):
                if r.get('example')=='context':continue
                hit,social=values[:2]
                keys=['all']
                if 'module' in r:
                    assert not social
                    keys.append('supplements')
                else:
                    keys.extend(('ordinary','catalog' if social else 'without_catalog'))
                for label in set(reserved(r)):
                    keys.append(label)
                    bucket='marked' if label in values[3] else 'unmarked'
                    q=strata.setdefault(label+'.'+bucket,dict(total=0,resolved=0,question=0,unique=0))
                    q['total']+=1
                    q['resolved']+=int(hit)
                    q['question']+=int(values[4])
                    q['unique']+=int(bucket=='marked' and len(values[3])==1)
                for k in keys:
                    record(k,hit)
                    if split=='test':content[k]+=int(values[2])
    with ExitStack() as stack:
        if name=='toolLLM':stack.enter_context(server(arm,workers))
        try:
            with ThreadPoolExecutor(workers,initializer=attach) as pool:
                running=set()
                for i,(panel,groups) in enumerate(tests(arm,split)):
                    running.add(pool.submit(work,panel,groups))
                    if len(running)>=2*workers:
                        done,running=wait(running,return_when=FIRST_COMPLETED)
                        for r in done:add(r)
                    if i%100==0:print(name,i,dict(stats),round(time.monotonic()-launch),flush=True)
                for r in running:add(r)
        finally:
            for p in models:p.stdin.close()
            for p in models:p.wait()
    assert stats['ordinary']==stats['catalog']+stats['without_catalog']
    assert wins['ordinary']==wins['catalog']+wins['without_catalog']
    assert stats['ordinary']==(19703 if split=='dev' else 28972)
    assert stats['supplements']==(0 if arm=='baseline' else 901 if split=='dev' else 1392)
    if split=='dev':
        assert not stats['field.hobby'] and not stats['kind.group'] and not stats['dialogues']
    else:
        assert stats['dialogues']==240 and stats['field.hobby']==396 and stats['kind.group']==204
    file='gemma/model.json' if name=='toolLLM' else name+'.zip'
    scores={k:dict(success=wins[k],total=stats[k]) for k in sorted(stats)}
    report=dict(model=name,sha256=trial['sha256'] if trial else manifest['files'][file],arm=arm,
                seconds=round(time.monotonic()-launch),split=split,scores=scores)
    if split=='dev':return report
    report["content"]={k:dict(success=content[k],total=stats[k]) for k in sorted(stats)}
    report['strata']=strata
    if trial:return report
    print(report,flush=True)
    (DEST/(name+'-test.json')).write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':evaluate(sys.argv[1],int(sys.argv[2]))
