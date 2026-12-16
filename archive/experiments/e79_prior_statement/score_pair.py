"""Compare conditional action choices. No target in inference. No live bot changes."""
from collections import Counter,defaultdict
import csv,random
import numpy as np
from contexts import BASE,ARMS,SEED,context,load,digest,json
from intervals import compare
from experiments.e37_planning.export import publish


def models():
    meta=json.loads((BASE/'fit.json').read_text())
    weights={}
    for tag in ARMS:
        path=BASE/(tag+'.npz')
        assert digest(path.read_bytes())==meta[tag]['sha']
        with np.load(path,allow_pickle=False) as params:
            weights[tag]=dict(params)
    return weights


def score(split,weights):
    records=list(load(split))
    signs=json.loads((BASE/'inventory.json').read_text())['signs']
    majority=json.loads((BASE/'fit.json').read_text())['majority']
    matching=defaultdict(set)
    blocks=defaultdict(list)
    for i,(r,features) in enumerate(records):
        matching[r[7]].add(r[8])
        if r[4] and r[6]:
            blocks[r[-1]].append(i)
    rng=random.Random(SEED)
    swaps={}
    for ids in blocks.values():
        perm=ids.copy()
        rng.shuffle(perm)
        swaps.update(dict(zip(ids,perm)))
    samples=defaultdict(list)
    output=[]
    confusion=Counter()
    for i,(r,features) in enumerate(records):
        module,uid,j,y,ok,short,known,key,prior,last=r
        pred=[context.choose(weights[a],*features) if ok else '' for a in ARMS]
        altered=''
        if i in swaps:
            altered=context.choose(weights['triple'],records[swaps[i]][1][0],*features[1:])
        output.append([module,uid,j,y,*pred,altered])
        for tag,t in zip(ARMS,pred):
            confusion[tag,y,t]+=1
        sets=['all']
        if short:
            sets.append('short')
        if known:
            sets.append('inventory')
        if len(matching[key])>1:
            sets.append('repeated_pair')
        for k in sets:
            samples[k].append((uid,y,pred[0],pred[1],altered))
    report={}
    def opposite(y,t):
        return {signs[y],signs.get(t)}=={'positive','negative'}
    for key,rows in samples.items():
        counts=compare([(u,y==a,y==b) for u,y,a,b,_ in rows],SEED)
        counts['majority']=sum(y==majority for _,y,*_ in rows)
        counts['signed']=sum(signs[y]!='neutral' for _,y,*_ in rows)
        counts['opposite']=[sum(opposite(y,r[idx]) for _,y,*r in rows) for idx in range(2)]
        if key=='inventory':
            counts['shuffled']=compare([(u,y==fake,y==b) for u,y,a,b,fake in rows],SEED)
            counts['different_statements']=sum(records[i][0][8]!=records[k][0][8] for i,k in swaps.items())
        report[key]=counts
    with (BASE/(split+'-confusion.csv')).open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['model','target','predicted','n'])
        writer.writerows([*k,v] for k,v in sorted(confusion.items()))
    name='toolVSS/response-history-'+split+'-predictions-v1'
    report['outputs']=dict(domain=name,sha=publish(name,'module uid question_index target pair triple shuffled'.split(),output))
    (BASE/(split+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(split,[(k,v['examples'],v['original']['count'],v['vector']['count'],v['opposite'])
                 for k,v in report.items() if k!='outputs'],flush=True)


def probes(weights):
    from probe_answers import sessions
    from collect_answers import PROBES
    from wirevm.reading import Readings
    reader=Readings('rvss')
    samples=defaultdict(Counter)
    for uid,q,gs in sessions():
        a=context.encode(gs)
        if not a:
            continue
        for t in PROBES:
            fs=[a,context.encode([reader.known[q]]),context.encode([reader.known[t]])]
            for tag in ARMS:
                samples[q,t,tag][context.choose(weights[tag],*fs)]+=1
    with (BASE/'probes.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['question','probe','model','choice','count'])
        w.writerows([*k,t,n] for k,counts in samples.items() for t,n in counts.most_common())


if __name__=='__main__':
    net=models()
    score('dev',net)
    score('test',net)
    probes(net)
