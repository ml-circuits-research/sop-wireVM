"""Masked, randomized multi-arm comparisons. One independent permutation per conversation."""
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import csv,json,random,sys
import numpy as np
from blind import examples,private,randomizer,root,write
from panels import panels,inputs
import blind
previous=root
short='--brief' in sys.argv
if short:
    sys.argv.remove('--brief')
    root=previous.parent/'e18_topics'
    blind.root=root
    private=private/'brief'
    private.mkdir(parents=True,exist_ok=True)
    arms=['control-greedy','control-selector','brief-greedy','brief-selector']
    comparisons=[(arms[0],arms[2]),(arms[1],arms[3]),(arms[2],arms[3]),(arms[0],arms[1])]
else:
    comparisons=[('greedy','search'),('greedy','selector'),('search','selector'),('greedy','bpe'),
                 ('greedy','spacy-greedy'),('selector','spacy-selector')]
    arms=['greedy','search','selector','spacy-greedy','spacy-selector','bpe']

def key(turns):return sha256(json.dumps(turns,ensure_ascii=False).encode()).hexdigest()
def prepare(wave):
    rng=randomizer(('brief-' if short else 'blind-')+str(wave))
    runs=examples(wave,arms)
    sessions=list(dict.fromkeys(k[:2] for k in runs))
    rng.shuffle(sessions)
    packet=[]
    for panel,session in sessions:
        order=arms.copy()
        rng.shuffle(order)
        turns=[]
        for (p,s,t),responses in runs.items():
            if p!=panel or s!=session:continue
            displayed={}
            for arm in order:
                history=responses[arm]
                displayed.setdefault(key(history),history)
            turns.append(list(displayed.values()))
        packet.append(turns)
    target=private/f'blind-{wave}.json'
    if target.exists():assert json.loads(target.read_text())==packet
    else:write(target,packet)
    # Reuse only exact full-history matches. Labels never enter model selection during generation.
    path=root/f'wave-{wave}/blind.csv'
    if wave>10 and not path.exists():
        ids={key(history) for group in packet for turn in group for history in turn}
        inherited={}
        prior_files=[previous/f'wave-{i}/blind.csv' for i in (10,22)
                     if i<wave or (i==wave and short)]
        if wave==39:
            prior_files.append(previous.parent/'e18_topics/wave-22/blind.csv')
            if short:
                prior_files.append(previous/'wave-39/blind.csv')
        for prior in prior_files:
            with prior.open() as f:
                for row in csv.DictReader(f):
                    if row['key'] in ids:inherited[row['key']]=row['label']
        with path.open('w') as f:
            wr=csv.writer(f,lineterminator='\n')
            wr.writerow(['key','label'])
            wr.writerows(sorted(inherited.items()))
        print(len(inherited),'identical contexts of',len(ids))
    print(len(packet),'sessions')
def lines(packet,start,stop):
    for i,session in enumerate(packet[start:stop],start+1):
        yield i,session

def review(wave,cmd,start,stop,codes='',*,ratings=None):
    packet=json.loads((private/f'blind-{wave}.json').read_text())
    path=ratings or root/f'wave-{wave}/blind.csv'
    if path.exists():
        with path.open() as f:grades={r['key']:r['label'] for r in csv.DictReader(f)}
    else:grades={}
    for i,session in lines(packet,start,stop):
        prior={}
        pending={}
        if cmd=='show':print('S',i)
        for j,variants in enumerate(session):
            if cmd=='show':
                print(variants[0][-1][0])
            for order,history in enumerate(variants):
                uid=key(history)
                text=history[-1][1]
                if uid not in grades:
                    pending[uid]=text
                    if cmd=='show':
                        parent=prior.get(key(history[:-1]),'-')
                        if parent in ('-','seen') and len(history)>1: print('prior', ' / '.join(r for u,r in history[:-1]))
                        repeat=any(r==text for _,r in history[:-1])
                        print(len(pending),parent,'*' if repeat else '',text or '[missing]')
                prior[uid]=list(pending).index(uid)+1 if uid in pending else 'seen'
        if cmd=='rate':
            block=codes[i-start-1].replace('-','')
            for uid,label in zip(pending,block,strict=True):
                grades[uid]={'n':'natural','g':'generic','x':'odd'}[label]
    if cmd=='rate':
        assert len(codes)==stop-start and len(grades)<1000
        with path.open('w') as f:
            wr=csv.writer(f,lineterminator='\n')
            wr.writerow(['key','label'])
            wr.writerows(sorted(grades.items()))
        print('Recorded',len(grades))
    elif cmd=='report':
        data=examples(wave,arms)
        result={}
        values=defaultdict(lambda:defaultdict(list))
        counts=Counter()
        for panel in panels:
            for item in inputs(panel):counts[panel,item['session']]+=1
        for arm in arms:
            totals=Counter()
            for (panel,s,t),record in data.items():
                history=record[arm]
                uid=key(history)
                label=grades[uid]
                if not history[-1][1]:assert label=='odd'
                values[arm][panel,s].append(int(label!='odd'))
                totals[label]+=1
            groups=values[arm]
            full=[v for k,v in groups.items() if len(v)==counts[k]]
            result[arm]=dict(totals,turns=sum(totals.values()),plausible=totals['natural']+totals['generic'],
                             sessions=len(full),clean=sum(all(v) for v in full))
        pairs={}
        for base,candidate in comparisons:
            changes=[]
            for k,v in values[base].items():
                changes.append([b-a for a,b in zip(v,values[candidate][k],strict=True)])
            delta=np.array([sum(z) for z in changes])
            count=np.array([len(z) for z in changes])
            ids=np.random.default_rng(5211).integers(len(count),size=(10000,len(count)))
            draws=100*delta[ids].sum(1)/count[ids].sum(1)
            pairs[base+' to '+candidate]=dict(gain_pp=round(100*delta.sum()/count.sum(),2),
                gained=sum(x==1 for z in changes for x in z),lost=sum(x==-1 for z in changes for x in z),
                bootstrap_95_pp=np.round(np.quantile(draws,[.025,.975]),2).tolist())
        write(path.with_name('comparison.json'),dict(results=result,paired=pairs))
        print(result)

if __name__=='__main__':
    cmd=sys.argv[1]
    wave=int(sys.argv[2])
    if cmd=='prepare':prepare(wave)
    elif cmd=='report':review(wave,cmd,0,36)
    else:review(wave,cmd,int(sys.argv[3]),int(sys.argv[4]),sys.argv[5].split() if cmd=='rate' else [])
