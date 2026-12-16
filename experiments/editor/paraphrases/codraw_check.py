"""Independent review and execution. This set is never added to the main training index."""
from codraw_style import ROOT,DIGEST
from materialize import *
from review import ask
from accepted import append_modules,existing
from diversity import core
from gateway import save,read

def screen(minutes,limit):
    until=time.monotonic()+minutes*60
    visited=set()
    while True:
        files=sorted((ROOT/'proposals').glob('*.gz'))
        for path in files:
            if path in visited:continue
            visited.add(path)
            dst=ROOT/'reviews'/path.name
            if dst.exists():continue
            batch=read(path)
            assert batch['source_sha256']==DIGEST and batch['engine']!='openai-luna'
            verdict=ask(batch,'openai-luna',staged=True)
            if not verdict:continue
            save(dst,verdict)
            print(path.name,verdict['valid'],flush=True)
        if len(visited)>=limit or time.monotonic()>until:break
        time.sleep(10)

def export():
    cx=db()
    reader=Readings('rvss')
    assert reader.cache_key==specification()['reader']
    blocked={r[0] for r in cx.execute('select text from blocked')}
    seen={r['proposal_sha256'] for r in existing('inspired')}
    items=[]
    columns='source session turn text syntax calls eligibility execution writer reviewer proposal_sha256 review_sha256 position inspiration_rows'.split()
    for path in sorted((ROOT/'reviews').glob('*.gz')):
        verdict=read(path)
        if not verdict['valid'] or verdict['batch'] in seen:continue
        batch=read(ROOT/'proposals'/path.name)
        assert verdict['control'] and batch['raw']==verdict['batch'] and verdict['judge']!=batch['engine']
        for r in batch['rows']:
            if not r['text']:continue
            idx,blob,turn,params=cx.execute('select idx,b.data,e.turn,e.bindings from example e join episode b on b.n=e.ep where e.g=? order by idx limit 1',(r['id'],)).fetchone()
            row=json.loads(zlib.decompress(blob))[turn]
            assert row['split']=='train' and group(row)[0]==r['id']
            for j,t in enumerate(r['text'],1):
                if j in verdict['verdicts'][r['id']]:continue
                text=render(t,json.loads(params))
                eligible='exclude-held-out-overlap' if normalized(text) in blocked or reserved(text) else 'train'
                items.append((idx,blob,turn,row,text,eligible,batch['engine'],verdict['judge'],batch['raw'],verdict['raw'],j,
                              ' '.join(map(str,batch['inspiration']))))
    readings=reader.read([x[4] for x in items],jobs=6,chunk=512)
    result=defaultdict(list)
    checks=Counter()
    for offset in range(0,len(items),300):
        data=items[offset:offset+300]
        syntax=readings[offset:offset+300]
        work=[(idx,i,blob,turn,text,s,0) for i,((idx,blob,turn,row,text,*_),s) in enumerate(zip(data,syntax,strict=True))]
        good,bad=verify(work,literal_parts=True)
        assert len(good)+len(bad)==len(data)
        errors={i:err for _,i,err in bad}
        for i,((_,_,turn,row,text,elig,*extra),syn) in enumerate(zip(data,syntax,strict=True)):
            state=errors.get(i,'ok')
            result[row['source']].append([row['source'],row['session'],turn,text,single(parse(syn)) if syn else '',
                                          row['calls'],elig,state,*extra])
            checks[elig,state]+=1
    print(dict(checks),flush=True)
    append_modules('inspired',columns,result)
if __name__=='__main__':
    if sys.argv[1]=='export':export()
    else:screen(int(sys.argv[1]),int(sys.argv[2]))
