"""Use the identical split of every source message and independent bot histories."""
import csv,gzip,hashlib,io,json
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus
from wirevm.reading import Readings
from wirevm.toolvss import ToolChat
from assemble_evidence import ROOT,WORK,parent,build
from baseline import held
from paired_reactions import TONES,start,decide
from compare import soda


def find(i):
    out={}
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        for j in positions[i].get(uid,()):
            t=ts[j]
            out[i,uid,j]=(t['texts'],t['circuits'])
    return out


def source():
    global positions
    positions=defaultdict(lambda:defaultdict(list))
    cases=held()
    for i,uid,j,*_ in cases:
        positions[i][uid].append(j)
    found={}
    with ProcessPoolExecutor(8) as p:
        for rows in p.map(find,range(120,145)):
            found.update(rows)
    messages=[]
    for i,u,j,label,circuits in cases:
        texts,graphs=found[i,u,j]
        assert circuits==graphs and len(texts)==len(graphs)
        messages.append(texts)
    return cases,messages


def compare_500(r):
    totals=Counter()
    trace=hashlib.sha256()
    prompts=list(soda())
    r.read([s for _,_,t,_ in prompts for s in t['texts']],jobs=9,chunk=400)
    models=[ToolChat(io.BytesIO(data)) for data in [parent('e63'),build()]]
    with (ROOT/'rvss-changes.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['uid','turn','message','e66','e69','direct','evidence'])
        for uid,j,t,_ in prompts:
            if j==1:
                last=[None,None]
                past=[set(),set()]
                for bot in models:
                    bot.reset()
            graphs=r.read(t['texts'])
            trace.update(json.dumps(graphs).encode())
            texts=[]
            for k,bot in enumerate(models):
                tag=['e66','e69'][k]
                text=bot.respond(dict(circuits=graphs))['text']
                act=bot.explanation['act']
                totals[tag+'_empty']+=not text
                totals[tag+'_repeat']+=text in past[k]
                totals[tag+'_understand']+=act=='understand'
                totals[tag+'_same_action']+=last[k]==act
                totals[tag+'_questions']+='?' in text
                past[k].add(text)
                last[k]=act
                texts.append(text)
            totals['total']+=1
            totals['unread']+=not all(graphs)
            if texts[0]!=texts[1]:
                proof=models[1].explanation.get('reaction',{})
                direct=proof.get('action')==last[1]
                if direct:
                    totals['direct']+=1
                    totals['direct_'+proof['sign']]+=1
                totals['changed']+=1
                terms=' / '.join(t['feature'] for t in proof.get('terms',[])[:3])
                w.writerow([uid,j,t['text'],*texts,last[1] if direct else '',terms])
    print(totals,flush=True)
    return dict(reader=r.cache_key,sha256=trace.hexdigest(),counts=totals)


def compare_held(r):
    cases,messages=source()
    sentences=sorted({t for ts in messages for t in ts})
    print(len(sentences),'sentences',flush=True)
    r.read(sentences,jobs=10,chunk=500)
    readings=[r.read(ts) for ts in messages]
    trace=hashlib.sha256(json.dumps(readings,separators=(',',':')).encode()).hexdigest()
    with ProcessPoolExecutor(8,initializer=start) as p:
        results=list(p.map(decide,readings,chunksize=96))
    counts=Counter()
    with (ROOT/'rvss-held-changes.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['module','uid','turn','target','e66','e69'])
        for (i,u,j,y,_),graphs,(a,b) in zip(cases,readings,results,strict=True):
            counts.update(total=1,unread=not all(graphs),e66=y==a,e69=y==b,changed=a!=b,
                          gained=a!=y==b,lost=a==y!=b)
            if y in TONES:
                counts.update(polar=1,polar_e66=y==a,polar_e69=y==b,
                              opposite_e66=a in TONES and TONES[y]!=TONES[a],
                              opposite_e69=b in TONES and TONES[y]!=TONES[b])
            if a!=b:
                w.writerow([i,u,j,y,a,b])
    return dict(reader=r.cache_key,sha256=trace,counts=counts)


if __name__=='__main__':
    r=Readings('rvss')
    for name,fn in [('soda',compare_500),('held',compare_held)]:
        report=fn(r)
        print(report,flush=True)
        (ROOT/f'rvss-{name}.json').write_text(json.dumps(report,indent=2)+'\n')
