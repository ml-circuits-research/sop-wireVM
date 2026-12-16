"""Contrast independent phrases in the paid cache with the size of an actual release."""
from collections import Counter
from diversity import core,HOME,read
from gateway import json
from catalog import db,zlib,normalized
import sys

def mix(end):
    cx=db()
    tasks={i:(g,form) for i,g,form in cx.execute('select rowid,g,text from task')}
    exact=set()
    templates=Counter()
    for (v,) in cx.execute('SELECT payload FROM good WHERE rowid<=?',(end,)):
        _,_,text,_,_,task=json.loads(zlib.decompress(v))
        exact.add(normalized(text))
        templates[tasks[task][1]]+=1
    print('published',sum(templates.values()),'distinct with values',len(exact),'masked phrases',len(templates),
          'cores',len(set(map(core,templates))))
    print('top 5',templates.most_common(5),'top 20 share',round(100*sum(v for k,v in templates.most_common(20))/end,2))
    pool=set()
    inventory=set()
    writers=Counter()
    for p in (HOME/'checked').glob('*.gz'):
        verdict=read(p)
        assert verdict['valid'] and verdict['control']
        for r in read(HOME/'candidates'/p.name)['rows']:
            for i,t in enumerate(r['text'],1):
                if i not in verdict['verdicts'][r['id']]:
                    inventory.add(r['id'])
                    pool.add(normalized(t))
                    writers[verdict['writer']]+=1
    print('approved templates',len(inventory),'approved alternatives',sum(writers.values()),
          'distinct approved before binding',len(pool),'cores',len(set(map(core,pool))))
    print('by generator',dict(writers))

if __name__=='__main__':mix(int(sys.argv[1]))
