"""Reproduce failures with original labels and exact new language. Never use model predictions."""
from materialize import *

def examples():
    cx=db()
    cx.execute('create table if not exists attempted(task INTEGER PRIMARY KEY, idx INTEGER)')
    reader=Readings('rvss')
    rows=[]
    queries=[
      """select s.idx,t.rowid,t.text,s.why,'expanded' from skip s join task t on t.rowid=s.task where s.why like 'refused:%' or s.why='syntax'""",
      """select coalesce((select idx from attempted where task=t.rowid),(select min(e.idx) from example e where e.g=t.g)),t.rowid,t.text,o.why,'distinct' from outcome o join task t on t.rowid=o.task where o.why like 'refused:%' or o.why='syntax'"""]
    values=[]
    for query in queries:
        for idx,task,template,reason,kind in cx.execute(query):
            b,i,bindings=cx.execute('select b.data,e.turn,e.bindings from example e join episode b on b.n=e.ep where idx=?',(idx,)).fetchone()
            text=render(template,json.loads(bindings))
            values.append((kind,idx,task,b,i,text,reason))
    for data,syn in zip(values,reader.read([x[-2] for x in values],jobs=2),strict=True):
        kind,idx,task,b,i,text,reason=data
        scene,expected,r=initial(b,i)
        row=dict(kind=kind,idx=idx,task=task,text=text,base=r['text'],calls=r['calls'],syntax=syn,reason=reason)
        try:
            if not syn:raise Refused('syntax')
            vm=scene.begin(single(parse(syn)),svg_version=2 if r['source'].startswith('studio-') else 1)
            row['missing']=[v for w in parse(r['calls']) for _,v in w.refs() if v.startswith('literal.') and v not in {a.id for a in vm.messages}]
            for call in parse(r['calls']):vm.step(call)
            after=close(vm)
            row['error']='other effect' if replace(after,previous=expected.previous)!=expected else 'ok'
        except Refused as exc:row['error']=str(exc)
        rows.append(row)
    from gateway import save
    save(HOME/'replayed-errors.json.gz',rows)
    print(len(rows),'results',Counter(r['error'] for r in rows).most_common(6))
    seen=set()
    for r in reversed(rows):
        if r['reason'] in seen:continue
        seen.add(r['reason'])
        print(r['base'],'=>',r['text'],'missing',r.get('missing'),'error',r['error'],flush=True)

if __name__=='__main__':examples()
