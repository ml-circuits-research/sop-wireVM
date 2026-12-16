"""Compile reviewed phrasings on the original board. Only executed, validated alternatives are retained."""
from catalog import *
from gateway import read
from collections import Counter
from multiprocessing import get_context
from functools import lru_cache
import subprocess,sys,time

def setup(cx):
    assert cx.execute("SELECT v FROM meta WHERE k='dataset'").fetchone()==(fingerprint(),)
    cx.executescript("""
      CREATE TABLE IF NOT EXISTS loaded(batch TEXT PRIMARY KEY,verdict TEXT);
      CREATE TABLE IF NOT EXISTS task(g TEXT,form TEXT,writer TEXT,judge TEXT,position INTEGER,text TEXT,done INTEGER DEFAULT 0,PRIMARY KEY(g,form));
      CREATE INDEX IF NOT EXISTS todo ON task(done);
      CREATE TABLE IF NOT EXISTS good(idx INTEGER, sig TEXT, number INTEGER, source TEXT, payload BLOB,
          PRIMARY KEY(idx,sig), UNIQUE(idx,number));
      CREATE TABLE IF NOT EXISTS skip(idx INTEGER, task INTEGER, why TEXT, PRIMARY KEY(idx,task));
    """)

def import_checks(cx):
    loaded={x[0] for x in cx.execute('SELECT batch FROM loaded')}
    for path in sorted((HOME/'checked').glob('*.gz'),key=lambda f:f.stat().st_mtime):
        if path.name in loaded:continue
        check=read(path)
        batch=read(HOME/'candidates'/path.name)
        assert check['valid'] and check['control'] and check['batch']==batch['raw']==path.name.split('.')[0]
        assert batch['engine']==check['writer']!=check['judge']
        for row in batch['rows']:
            for pos,text in enumerate(row['text'],1):
                if pos in check['verdicts'][row['id']]:continue
                cx.execute('INSERT OR IGNORE INTO task(g,form,writer,judge,position,text) VALUES(?,?,?,?,?,?)',
                    (row['id'],normalized(text),batch['raw'],check['raw'],pos,text))
        cx.execute('INSERT INTO loaded VALUES(?,?)',(path.name,check['raw']))
    cx.commit()

@lru_cache(1024)
def initial(blob,turn):
    ep=json.loads(zlib.decompress(blob))
    s=restore(ep[0]['state'])
    for r in ep[:turn]:s,_=replay(s,r)
    expected,_=replay(s,ep[turn])
    return s,expected,ep[turn]

def verify(chunk,*,literal_parts=False):
    passed=[]
    errors=[]
    lines=[]
    for idx,task,blob,turn,text,syntax,number in chunk:
        if not syntax:
            errors.append((idx,task,'syntax'))
            continue
        try:
            s,expected,row=initial(blob,turn)
            syntax=single(parse(syntax))
            vm=s.begin(syntax,literal_parts=literal_parts,svg_version=2 if row['source'].startswith('studio-') else 1)
            for call in parse(row['calls']):vm.step(call)
            after=close(vm)
            # The stored surface of a pending user's last question may differ, never the pending choice.
            if replace(after,previous=expected.previous)!=expected or vm.response!=row['response'] or (
                    single(vm.events)!=row['trace'] or (digest(vm.svg) if vm.svg else '')!=row['svg_sha256']):
                errors.append((idx,task,'different execution'))
                continue
            lines.append(single((*vm.state,*vm.messages,*vm.events)))
            payload=(row['session'],row['turn'],text,syntax,row['calls'],task)
            passed.append((idx,digest(normalized(text))[:24],number,row['source'],zlib.compress(pack(payload),2)))
        except Refused as e:
            errors.append((idx,task,'refused: '+str(e).split(':')[0][:60]))
    if lines:
        checked=subprocess.run(['node',str(HERE/'validate.mjs')],input=single(PUBLIC)+'\n'+'\n'.join(lines)+'\n',
                               text=True,capture_output=True)
        if checked.returncode or not checked.stdout.startswith(str(len(lines))+' editor circuits accepted'):
            raise ValueError('schema check '+checked.stderr[:450])
    return passed,errors

def materialize(batch,limit,jobs):
    reader=Readings('rvss')
    assert reader.cache_key==specification()['reader']
    cx=db()
    setup(cx)
    blocked={r[0] for r in cx.execute('SELECT text FROM blocked')}
    total=0
    while total<limit:
        import_checks(cx)
        wanted=[]
        work=[]
        skips=[]
        seen=defaultdict(set)
        prior={}
        # Cover each source before returning for further variants. Stable within a group.
        for task,g,template in cx.execute("""SELECT id,g,text FROM
              (SELECT rowid AS id,g,text,done,row_number() OVER(PARTITION BY g ORDER BY rowid) AS nth FROM task)
              WHERE done=0 ORDER BY nth,id"""):
            work.append((task,))
            for idx,blob,turn,bindings in cx.execute("""SELECT e.idx,b.data,e.turn,e.bindings FROM example e
                JOIN episode b ON b.n=e.ep WHERE e.g=?""",(g,)):
                if idx not in prior:
                    present=list(cx.execute('SELECT sig,number FROM good WHERE idx=?',(idx,)))
                    prior[idx]=max((r[1] for r in present),default=0)
                    seen[idx].update(r[0] for r in present)
                text=render(template,json.loads(bindings))
                form=normalized(text)
                sig=digest(form)[:24]
                if not form or len(text)>420 or form in blocked or reserved(text):
                    skips.append((idx,task,'reserved or length'))
                elif sig in seen[idx]:
                    skips.append((idx,task,'duplicate'))
                elif prior[idx]>=20:
                    skips.append((idx,task,'cap'))
                else:
                    seen[idx].add(sig)
                    wanted.append((idx,task,blob,turn,text,prior[idx]))
            if len(wanted)+len(skips)>=batch:break
        if not work:break
        t=time.monotonic()
        texts=[w[4] for w in wanted]
        syn=reader.read(texts,jobs=jobs,chunk=max(256,len(texts)//jobs+1))
        readtime=time.monotonic()-t
        print(len(texts),'requests',len(set(texts)),'distinct in batch',round(readtime,2),'s reading',flush=True)
        items=[(*w[:5],sop,w[5]) for w,sop in zip(wanted,syn,strict=True)]
        chunks=[items[i:i+1200] for i in range(0,len(items),1200)]
        ok=0
        with get_context('fork').Pool(min(jobs,len(chunks) or 1)) as pool:
            for approved,failures in pool.imap(verify,chunks):
                for idx,sig,_,src,data in approved:
                    if prior[idx]>=20:continue
                    prior[idx]+=1
                    cx.execute('INSERT INTO good VALUES(?,?,?,?,?)',(idx,sig,prior[idx],src,data))
                    ok+=1
                skips.extend(failures)
        cx.executemany('INSERT INTO skip VALUES(?,?,?)',skips)
        cx.executemany('UPDATE task SET done=1 WHERE rowid=?',work)
        cx.commit()
        total+=len(items) or len(skips)
        print('saved',ok,'excluded',Counter(s[-1] for s in skips).most_common(6),'batch seconds',
              round(time.monotonic()-t,2),'total checked',total,flush=True)
        if len(reader.known)>600000:
            reader.known.clear()
            reader.asked.clear()

if __name__=='__main__':
    materialize(*map(int,sys.argv[1:]))
