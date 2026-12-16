"""Keep original failures. Re-execute affected turns with constituent evidence and restore working variants."""
from distinct import *
from gateway import save,read

def run():
    cx=db()
    creation(cx)
    cx.execute("""create table if not exists recovered(task integer primary key,reading text, result text)""")
    records=read(HOME/'replayed-errors.json.gz')
    cases=[r for r in records if r['kind']=='distinct' and not cx.execute('select 1 from recovered where task=?',(r['task'],)).fetchone()]
    source={t:(g,s) for t,g,s in cx.execute('select rowid,g,text from task')}
    reserved_text={t[0] for t in cx.execute('select text from blocked')}
    work=[]
    reasons={}
    for case in cases:
        idx,task,text=case['idx'],case['task'],case['text']
        if not case['syntax']:
            reasons[task]='no valid rvss reading'
            continue
        b,i,params=cx.execute('select b.data,e.turn,e.bindings from episode b join example e on b.n=e.ep where idx=?',(idx,)).fetchone()
        assert render(source[task][1],json.loads(params))==text
        if reserved(text) or normalized(text) in reserved_text or len(text)>420:
            reasons[task]='reserved'
        elif signature(redact(text,json.loads(params)))!=signature(source[task][1]):
            reasons[task]='cannot reconstruct'
        else:
            work.append((idx,task,b,i,text,case['syntax'],0))
    good,bad=verify(work,literal_parts=True)
    cx.execute('BEGIN IMMEDIATE')
    for idx,task,why in bad:reasons[task]=why
    for idx,sig,_,src,payload in good:
        task=json.loads(zlib.decompress(payload))[-1]
        form=signature(source[task][1])
        if cx.execute('select 1 from distinct_good where sig=? or construction=?',(sig,form)).fetchone():
            reasons[task]='already represented'
            continue
        n=cx.execute('select coalesce(max(number),0)+1 from distinct_good where idx=?',(idx,)).fetchone()[0]
        if n>20:
            reasons[task]='above 20, retained in semantic'
            continue
        cx.execute('insert into distinct_good values(?,?,?,?,?,?,?)',(idx,sig,n,src,payload,form,task))
        reasons[task]='recovered'
    assert len(cases)==len(reasons)
    cx.executemany('insert into recovered values(?,?,?)',((t,'rvss',v) for t,v in reasons.items()))
    cx.commit()
    print('new',Counter(reasons.values()),'cumulative',list(cx.execute('select result,count(*) from recovered group by result')))
if __name__=='__main__':run()
