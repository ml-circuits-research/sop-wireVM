"""External index to join approved wordings to training episodes. Dev and test supply exclusions only."""
import sqlite3,zlib
from groups import *
from gateway import HOME,key,pack

def db():
    db=sqlite3.connect(HOME/'index.sqlite')
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('PRAGMA synchronous=NORMAL')
    return db

def index():
    cx=db()
    cx.executescript("""
      CREATE TABLE IF NOT EXISTS episode (n INTEGER PRIMARY KEY, data BLOB);
      CREATE TABLE IF NOT EXISTS example (idx INTEGER PRIMARY KEY, g TEXT, ep INTEGER, turn INTEGER, bindings TEXT);
      CREATE TABLE IF NOT EXISTS blocked (text TEXT PRIMARY KEY);
      CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
    """)
    old=cx.execute("SELECT v FROM meta WHERE k='dataset'").fetchone()
    if old:
        assert old[0]==fingerprint()
        return
    blocked=set()
    for row in csv.DictReader((HERE.parent/'diagram_dialogue/wording-test.csv').open()):
        blocked.update(normalized(row[k]) for k in ('text','reply') if row[k])
    for table in ('test','webmeet'):
        for row in records('toolVSS/diagram-dialogue-v1/'+table):
            blocked.update(normalized(row[k]) for k in ('text','reply') if row[k])
    n=idx=0
    for ep in episodes(('train','dev','test')):
        if ep[0]['split']!='train':
            blocked.update(normalized(row['text']) for row in ep)
            continue
        cx.execute('INSERT INTO episode VALUES(?,?)',(n,zlib.compress(pack(ep),2)))
        for r in ep:
            uid,f,m,v=group(r)
            cx.execute('INSERT INTO example VALUES(?,?,?,?,?)',(idx,uid,n,int(r['turn']),pack(v)))
            idx+=1
        n+=1
        if n%50000==0:print(n,idx,flush=True)
    assert n==specification()['counts']['train.sessions'] and idx==specification()['counts']['train.turns']
    cx.executemany('INSERT INTO blocked VALUES(?)',((s,) for s in sorted(blocked)))
    cx.execute('CREATE INDEX IF NOT EXISTS by_group ON example(g)')
    cx.execute('INSERT INTO meta VALUES(?,?)',('dataset',fingerprint()))
    cx.commit()
    print(n,idx,len(blocked),'indexed')

if __name__=='__main__':index()
