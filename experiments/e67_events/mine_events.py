"""Collect associations of graph evidence and a supported information request from SODA."""
import csv,gzip,json,hashlib
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from triples import ROOT,WORK
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import event_questions as eq,focus


def scan(i):
    c=Counter()
    forms={}
    result=[]
    with gzip.open(WORK/f'scale-soda-{i:04}.csv.gz','rt') as f:
        for uid,j,n,detail,single,q,h,g,text,new in csv.reader(f):
            if q not in frequent or detail!='1':
                continue
            c['frequent']+=1
            if (q,h) not in forms:
                forms[q,h]=eq.question(q,parse(multiline(h)))
            form=forms[q,h]
            if not form:
                continue
            c['licensed_form']+=1
            wires=parse(multiline(g))
            event=eq.event(wires)
            if not event:
                continue
            c['event']+=1
            if not eq.licensed(form,event,focus.tokens(wires)):
                continue
            c['compatible']+=1
            result.append([i,uid,j,n,text,q,single,*event['features']])
    return c,result


if __name__=='__main__':
    with (WORK/'forms.csv').open() as f:
        frequent={q for q,n in csv.reader(f) if int(n)>=15}
    totals=Counter()
    pairs=defaultdict(set)
    examples=[]
    with ProcessPoolExecutor(10) as pool:
        for c,rows in pool.map(scan,range(120)):
            totals.update(c)
            examples.extend(rows)
            for i,uid,j,n,text,q,single,*keys in rows:
                for key in keys:
                    pairs[key,q].add(text)
    with gzip.open(WORK/'eligible.csv.gz','wt') as f:
        csv.writer(f,lineterminator='\n').writerows(examples)
    with (WORK/'associations.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        for (key,q),s in sorted(pairs.items(),key=lambda p:-len(p[1])):
            if len(s)>=4:
                w.writerow([len(s),key,q])
    totals['associations_four_inputs']=sum(len(s)>=4 for s in pairs.values())
    print(totals,flush=True)
    (ROOT/'mining.json').write_text(json.dumps(totals,indent=2)+'\n')
