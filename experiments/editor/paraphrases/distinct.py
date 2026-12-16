"""Keep each new lexical construction once. Execute a representative, preserving all bindings and context."""
from materialize import *
from diversity import core,redact

def creation(cx):
    setup(cx)
    cx.executescript("""
      CREATE TABLE IF NOT EXISTS distinct_good(idx INTEGER, sig TEXT UNIQUE, number INTEGER, source TEXT, payload BLOB,
            construction TEXT UNIQUE, task INTEGER UNIQUE, UNIQUE(idx,number));
      CREATE TABLE IF NOT EXISTS outcome(task INTEGER PRIMARY KEY, why TEXT);
      CREATE TABLE IF NOT EXISTS attempted(task INTEGER PRIMARY KEY, idx INTEGER);
    """)

def signature(t):
    return ' '.join(core(t))

def choose(cx,batch,excluded,banned):
    counts=dict(cx.execute('select idx,max(number) from distinct_good group by idx'))
    used=set(r[0] for r in cx.execute('select construction from distinct_good'))
    sigs=set(r[0] for r in cx.execute('select sig from distinct_good'))
    wanted=[]
    decisions={}
    keys={}
    # Reuse the original scene when several variants are available, without copying them to all scenes.
    for task,g,template in cx.execute("""select rowid,g,text from task t
          where not exists(select 1 from outcome o where o.task=t.rowid) order by rowid"""):
        phrase=signature(template)
        if not phrase or phrase in excluded:
            decisions[task]='already in base or empty'
            continue
        if phrase in used:
            decisions[task]='repeated construction'
            continue
        why='no eligible source'
        for idx,blob,turn,bindings in cx.execute("""SELECT e.idx,b.data,e.turn,e.bindings FROM example e
                JOIN episode b ON b.n=e.ep WHERE e.g=? ORDER BY e.idx""",(g,)):
            if counts.get(idx,0)>=20:continue
            params=json.loads(bindings)
            text=render(template,params)
            form=normalized(text)
            sig=digest(form)[:24]
            if not form or len(text)>420 or form in banned or reserved(text):
                why='reserved or length'
                continue
            if sig in sigs:
                why='duplicate full text'
                continue
            if signature(redact(text,params))!=phrase:
                why='binding not reversible'
                continue
            used.add(phrase)
            sigs.add(sig)
            keys[task]=phrase
            counts[idx]=counts.get(idx,0)+1
            wanted.append((idx,task,blob,turn,text,counts[idx]))
            why='pending'
            break
        decisions[task]=why
        if len(wanted)>=batch:break
    return wanted,decisions,keys

def run(batch,jobs,minutes):
    expiry=time.monotonic()+minutes*60
    cx=db()
    creation(cx)
    reader=Readings('rvss')
    assert reader.cache_key==specification()['reader']
    excluded={signature(t['text']) for t in groups()}
    banned={r[0] for r in cx.execute('select text from blocked')}
    while True:
        t=time.monotonic()
        import_checks(cx)
        wanted,decisions,keys=choose(cx,batch,excluded,banned)
        if not decisions:
            if time.monotonic()>=expiry:break
            time.sleep(45)
            continue
        print('chosen',len(wanted),'scanned',len(decisions),'distinct only',flush=True)
        if wanted:
            texts=[w[4] for w in wanted]
            syn=reader.read(texts,jobs=jobs,chunk=max(128,len(texts)//jobs+1))
            items=[(*w[:5],sop,w[5]) for w,sop in zip(wanted,syn,strict=True)]
            chunks=[items[i:i+500] for i in range(0,len(items),500)]
            cx.execute('begin immediate')
            cx.executemany('insert into attempted values(?,?)', ((w[1],w[0]) for w in wanted))
            accepted=Counter(dict(cx.execute('select idx,max(number) from distinct_good group by idx')))
            with get_context('fork').Pool(min(jobs,len(chunks))) as pool:
                for approved,failures in pool.imap(verify,chunks):
                    for idx,sig,_,src,data in approved:
                        task=json.loads(zlib.decompress(data))[-1]
                        assert decisions[task]=='pending'
                        if accepted[idx]>=20:
                            decisions[task]='above 20, retained in semantic'
                            continue
                        if cx.execute('select 1 from distinct_good where sig=? or construction=?',(sig,keys[task])).fetchone():
                            decisions[task]='already represented'
                            continue
                        decisions[task]='accepted'
                        accepted[idx]+=1
                        assert accepted[idx]<=20
                        cx.execute('insert into distinct_good values(?,?,?,?,?,?,?)',
                                   (idx,sig,accepted[idx],src,data,keys[task],task))
                    for idx,task,why in failures:decisions[task]=why
        assert 'pending' not in decisions.values()
        cx.executemany('insert into outcome values(?,?)',decisions.items())
        cx.commit()
        print('total',cx.execute('select count(*) from distinct_good').fetchone()[0],
              'seconds',round(time.monotonic()-t,1),'batch',Counter(decisions.values()).most_common(8),flush=True)
        if time.monotonic()>=expiry:break
        if len(reader.known)>600000:
            reader.known.clear()
            reader.asked.clear()
if __name__=='__main__':run(*map(int,sys.argv[1:]))
