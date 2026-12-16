"""Context-licensed exact surface coverage, counting every SODA response sentence once."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter,defaultdict
import csv,gzip,json,re
from bank import ROOT,WORK
from wirevm import corpus,parse
from experiments.e53_chat import legacy
from wirevm.tools import focus
from experiments.e38_dialogue.mine import shape

BANK={r['text']:(r['group'],r['tense']) for r in csv.DictReader((ROOT/'bank.csv').open()) if ' || ' not in r['circuits']}
MULTI={r['text']:r['group'] for r in csv.DictReader((ROOT/'bank.csv').open()) if ' || ' in r['circuits']}
# Reusing a literal only counts when the input licenses the specific tool and a complete surface.
def scan(i):
    totals=Counter()
    hits=Counter()
    unresolved=Counter()
    examples={}
    mod=f'scale-soda-{i:04}'
    with gzip.open(WORK/(mod+'.csv.gz'),'wt') as f:
        wr=csv.writer(f,lineterminator='\n')
        for uid,split,ts in corpus.load(mod):
            for n,(x,y) in enumerate(zip(ts,ts[1:])):
                totals['responses']+=1
                totals['questions']+=int('?' in y['text'])
                totals['sentences']+=len(y['texts'])
                both=MULTI.get(y['text'])
                ready=all(x['circuits']) and x['role']!=y['role'] and (
                    bool(both) or any(t in BANK for t in y['texts']))
                if ready:
                    sentences=[parse(s) for s in x['circuits']]
                    wires=sum(sentences,[])
                    rules=focus.boundaries(sentences)
                acts=[]
                for t,sop in zip(y['texts'],y['circuits'],strict=True):
                    act=''
                    if ready and sop and not ('questions' in rules and '?' in t):
                        if both and legacy.eligible(wires,both):
                            act=both
                        elif t in BANK:
                            a,tense=BANK[t]
                            if a.startswith('event-'):
                                if focus.licensed(a,tense,legacy.event(sentences[-1])):
                                    act=a
                            elif legacy.eligible(wires,a):
                                act=a
                    acts.append(act)
                    if act:
                        hits[act]+=1
                    else:
                        form=shape(sop).replace('\n',' ') if sop else 'unread'
                        unresolved[form]+=1
                        examples.setdefault(form,t)
                if both and all(acts) or len(acts)==1 and acts[0]:
                    totals['whole_surface']+=1
                if len(acts)==2 and acts[0] in ('positive','support','ack','difficult','celebrate','interested','understand') and acts[1].startswith('event-'):
                    totals['join']+=1
                    totals['whole_surface']+=1
                if i<120 and split=='train' and ready and any(a.startswith('event-') for a in acts):
                    j=next(k for k,a in enumerate(acts) if a.startswith('event-'))
                    label=acts[j]
                    if j==1 and acts[0] in ('positive','support','ack','difficult','celebrate','interested','understand'):
                        label='join:'+acts[0]+':'+label
                    wr.writerow([mod,uid,n,label,x['text'],ts[n-1]['texts'][-1] if n else '',y['texts'][j],
                                 json.dumps(x['circuits'],separators=(',',':'))])
    # Bound any form missing from all local rankings. Recount shortlisted forms exactly.
    top=unresolved.most_common(5000)
    with gzip.open(WORK/f'unresolved-{i}.csv.gz','wt') as f:
        csv.writer(f,lineterminator='\n').writerows(unresolved.items())
    return totals,hits,[(form,c,examples[form]) for form,c in top]


def run():
    WORK.mkdir(parents=True,exist_ok=True)
    totals,hits,short,ex=Counter(),Counter(),Counter(),{}
    tail=0
    with ProcessPoolExecutor(13) as pool:
        for i,(counts,groups,top) in enumerate(pool.map(scan,range(145))):
            totals.update(counts)
            hits.update(groups)
            for form,c,t in top:
                short[form]+=c
                ex.setdefault(form,t)
            tail+=top[-1][1] if len(top)==5000 else 0
            if i%15==0:
                print(i,totals,flush=True)
    lower=short.most_common(20)[-1][1]
    assert lower>tail
    candidates={f for f,c in short.items() if c+tail>=lower}
    exact=Counter()
    for i in range(145):
        with gzip.open(WORK/f'unresolved-{i}.csv.gz','rt') as f:
            for form,c in csv.reader(f):
                if form in candidates:
                    exact[form]+=int(c)
    with (ROOT/'unexplained.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['count','example','normalized_graph'])
        for form,count in exact.most_common(20):
            w.writerow([count,ex[form],form])
    tools=Counter()
    for a,n in hits.items():
        tools[focus.operation(a)]+=n
    report=dict(totals=totals,licensed=sum(hits.values()),tools=tools,by_act=hits,omitted_upper_bound=tail,
                measured='exact licensed sentence surfaces, all splits, 145 modules, adjacent turns')
    (ROOT/'coverage.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    run()
