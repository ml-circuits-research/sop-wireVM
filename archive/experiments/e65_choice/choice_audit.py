"""Measure executed actions, full paired logs, regression checks and recurrent family counts."""
import csv,io,json,gzip,hashlib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from data import ROOT,WORK,base
from compare import score,panel,soda,catalog
from compare_frames import long
from wirevm.toolvss import ToolChat
from experiments.e65_choice.assemble_choice import build


def candidate():
    return ToolChat(io.BytesIO(build()))


def worker():
    global models
    models=[base(),candidate()]


def isolated(row):
    i,uid,j,target,circuits=row
    output=[]
    for bot in models:
        bot.reset()
        reply=bot.respond(dict(circuits=circuits))
        output.extend([bot.explanation.get('act',''),int(not reply['text'])])
    return [i,uid,j,target,*output]


def save(stem,header,rows):
    for n in range(0,len(rows),999):
        with (ROOT/f'{stem}-{n//999:02}.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(header)
            w.writerows(rows[n:n+999])


def primary():
    held=json.loads((ROOT/'held.json').read_text())
    raw=gzip.decompress((WORK/'held.jsonl.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==held['sha256']
    with ProcessPoolExecutor(10,initializer=worker) as pool:
        rows=list(pool.map(isolated,map(json.loads,raw.splitlines()),chunksize=100))
    save('decisions',['module','uid','turn','label','e63','empty63','e65','empty65'],rows)
    freq=Counter(r[3] for r in rows)
    assert freq==held['families']
    broad=[k for k,n in freq.items() if n>=50]
    result=dict(size=len(rows),macro_families=len(broad))
    table=[]
    for tag,pos in [('e63',4),('e65',6)]:
        hits=Counter(r[3] for r in rows if r[3]==r[pos])
        result[tag]=dict(matches=sum(hits.values()),micro=sum(hits.values())/len(rows),
                         macro=sum(hits[k]/freq[k] for k in broad)/len(broad),
                         empty=sum(r[pos+1] for r in rows),
                         actions=Counter(r[pos] for r in rows))
        table.append(hits)
    result['paired']=dict(only_e63=sum(r[4]==r[3]!=r[6] for r in rows),
                          only_e65=sum(r[6]==r[3]!=r[4] for r in rows))
    with (ROOT/'families.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['reference','examples','correct_e63','correct_e65','macro'])
        for k,n in sorted(freq.items()):
            w.writerow([k,n,table[0][k],table[1][k],int(n>=50)])
    (ROOT/'primary.json').write_text(json.dumps(result,indent=2)+'\n')
    for tag in ['e63','e65']:
        print(tag,{k:v for k,v in result[tag].items() if k!='actions'},flush=True)


def replay():
    a,b=base(),candidate()
    report={}
    for label,fn in [('scripts',panel),('soda',soda),('long',long)]:
        inputs=list(fn())
        old,x=score(a,inputs)
        current,y=score(b,inputs)
        changes=[]
        for u,v in zip(x,y,strict=True):
            assert u[:2]==v[:2]
            if u!=v:
                changes.append([*u,*v[2:]])
        report[label]=dict(e63=old,e65=current,changed=len(changes),actions63=Counter(r[-1] for r in x),
                           actions65=Counter(r[-1] for r in y))
        save(label,['uid','turn','reply63','act63','reply65','act65'],changes)
        print(label,len(changes),current,report[label]['actions65'].most_common(5),flush=True)
    report['catalog']=catalog(b)
    print(report['catalog']['counts'],flush=True)
    (ROOT/'replay.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    primary()
    replay()
