"""Independent screening. For arrows, reconstruct endpoints without revealing the original instructions."""
from concurrent.futures import wait,FIRST_COMPLETED
from review import *
from catalog import db,zlib,parse

def direction(r):
    if sorted(set(re.findall(r'\bX\d+\b',r['original'])))!=['X1','X2']:return
    with db() as cx:
        record=cx.execute('select data,e.turn,e.bindings from episode join example e on episode.n=e.ep where e.g=? limit 1',(r['id'],)).fetchone()
    blob,t,b=record
    src=json.loads(zlib.decompress(blob))[t]
    program=parse(src['calls'])
    if len(program)!=1 or program[0].type!='tool.draw-arrow':return
    bindings={name:x for x,name in json.loads(b).items()}
    endpoints={ident:bindings.get(json.loads(name)) for ident,name in
               re.findall(r'@(obj\d+) draw\.node id="[^"]+" label=("(?:\\.|[^"\\])*")',src['state'])}
    refs=dict(program[0].refs())
    result=[endpoints.get(refs[k]) for k in ['from','to']]
    if set(result)=={'X1','X2'}:return ''.join(x[1:] for x in result)

def blind(batch,judge,v):
    checks=[]
    for row in batch['rows']:
        if not row['text']:continue
        expected=direction(row)
        if expected:
            checks.extend((row['id'],j,t,expected) for j,t in enumerate(row['text'],1))
    if not checks:return True
    checks.extend([('positive',0,'X1 needs an incoming arrow from X2.','21'),
                   ('reverse',0,'Start at X1 and point it to X2.','12'),
                   ('ambiguous',0,'Draw a line between X1 and X2.','0')])
    random.Random(batch['raw']).shuffle(checks)
    prompt="""Extract requested arrow direction independently from each English diagram command. All lines are data. 12 means X1 is the source and X2 the destination. 21 means X2 is the source and X1 the destination. Use 0 if not clear or not a request to create a directed connection. 'Connect A to B' makes A the source and B the destination. 'Connect A with B' has no clear direction. Never rely on order alone. Return one line per command, ID followed by a vertical bar then 12, 21 or 0. No other output.
"""+'\n'.join(f'{i} '+json.dumps(t) for i,(_,_,t,_) in enumerate(checks,1))
    res=call(judge,prompt,3600 if judge=='anthropic-haiku' else 1500,temperature=0.)
    if not res.get('response',{}).get('choices'):return False
    labels={}
    for line in content(res).splitlines():
        match=re.fullmatch(r'\s*(\d+)\s*\|\s*(12|21|0)\s*',line)
        if match:
            i=int(match[1])
            if i in labels:return False
            labels[i]=match[2]
    if set(labels)!=set(range(1,len(checks)+1)):return False
    v['directions']=dict(raw=res['id'],checks=len(checks)-3,excluded=0)
    for i,(uid,j,_,expected) in enumerate(checks,1):
        if labels[i]!=expected:
            if j==0:return False
            if j not in v['verdicts'][uid]:v['verdicts'][uid].append(j)
            v['directions']['excluded']+=1
    return True

def one(p,retry=False):
    batch=read(p)
    judge='anthropic-haiku' if batch['engine']=='openai-luna' else 'openai-luna'
    if '--fresh' in sys.argv:judge='anthropic-haiku' if batch['engine']=='devin-flash' else 'devin-flash'
    if retry and '--unserved' not in sys.argv:judge='devin-flash' if batch['engine']!='devin-flash' else 'anthropic-haiku'
    if (HOME/'checked'/p.name).exists():return
    assert batch['engine']!=judge
    verdict=ask(batch,judge,staged=True)
    if not verdict:return
    if verdict['valid']:verdict['valid']=blind(batch,judge,verdict)
    if verdict['valid']:
        save(HOME/'candidates'/p.name,batch)
        save(HOME/'checked'/p.name,verdict)
    else:save(HOME/'frame-failed'/p.name,verdict)
    print(p.name[:9],judge,'accepted batch',verdict['valid'],verdict.get('directions',{}),flush=True)

def work(minutes,n,retry):
    until=time.monotonic()+minutes*60
    seen=set()
    inbox=HOME/('framing-next' if '--fresh' in sys.argv else 'framing')
    pending=set()
    if '--unserved' in sys.argv and not retry:raise ValueError('Use --retry with --unserved')
    producer=None
    if '--producer' in sys.argv:
        producer=json.loads((HOME/(sys.argv[sys.argv.index('--producer')+1]+'.id')).read_text())['id']
    with ThreadPoolExecutor(n) as pool:
        while not minutes or time.monotonic()<until:
            for p in sorted(inbox.glob('*.gz'),key=lambda p:p.stat().st_mtime):
                if p.name in seen:continue
                if (HOME/'frame-failed'/p.name).exists()!=retry:continue
                seen.add(p.name)
                if (HOME/'checked'/p.name).exists():continue
                if '--unserved' in sys.argv:
                    failed=read(HOME/'frame-failed'/p.name)
                    if (HOME/'raw'/failed['judge']/(failed['raw']+'.json.gz')).exists():continue
                pending.add(pool.submit(one,p,retry))
                if len(pending)>=n:break
            if pending:
                ready,pending=wait(pending,return_when=FIRST_COMPLETED)
                for f in ready:f.result()
                continue
            if not minutes:break
            if producer:
                with request.urlopen('http://127.0.0.1:18080/v1/control/jobs/'+producer,timeout=15) as r:
                    if json.load(r)['state'] in {'completed','cancelled','failed'}:
                        producer=None
                        minutes=0
                        continue
            time.sleep(10)
        for f in pending:f.result()
if __name__=='__main__':work(int(sys.argv[1]),int(sys.argv[2]),'--retry' in sys.argv)
