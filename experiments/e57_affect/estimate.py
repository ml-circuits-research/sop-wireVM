"""Calibrate lexical evidence on the development split only, then check verb and modifier scope."""
import csv,gzip,json,math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from emotions import comments,WORD
from collect import ROOT,WORK
from wirevm.tools import appraisal
from wirevm.corpus import multiline
from wirevm import parse
from archive import records
from fit import save
from wirevm.converse import open_chat

SIGNS=['positive','negative','other']


def observations(split):
    return [(set(WORD.findall(t.lower())),s if s in SIGNS else 'other') for uid,t,s in comments(split)]


def table(alpha,weight):
    totals=json.loads((ROOT/'counts.json').read_text())
    prior=np.array([[totals[src][k] for k in SIGNS] for src in ['go','soda']],float)
    prior/=prior.sum(axis=1,keepdims=True)
    words=list(csv.reader(gzip.open(WORK/'counts.csv.gz','rt')))[1:]
    cnt=np.array([r[1:] for r in words],float).reshape((-1,2,3))
    lift=np.log((cnt+alpha*prior)/(cnt.sum(axis=2,keepdims=True)+alpha)/prior)
    scores=lift[:,0]+weight*lift[:,1]
    signs=scores[:,:2].argmax(axis=1)
    separation=abs(scores[:,0]-scores[:,1])
    return {row[0]:(SIGNS[idx],sep,list(map(int,row[1:]))) for idx,sep,s,row in zip(signs,separation,scores,words)
            if s[idx]>s[2] and s[idx]>0}


def lexical_report(data,lut,threshold):
    counts=Counter()
    for words,gold in data:
        choices=[(lut[x][1],lut[x][0]) for x in words if x in lut and lut[x][1]>=threshold]
        pred=max(choices)[1] if choices else 'other'
        counts[gold,pred]+=1
    f1=[]
    for k in SIGNS:
        tp=counts[k,k]
        f1.append(2*tp/max(1,sum(counts[g,k]+counts[k,g] for g in SIGNS)))
    return dict(macro_f1=sum(f1)/3,confusion=[[counts[a,b] for b in SIGNS] for a in SIGNS])


def calibrate():
    dev=observations('dev')
    trace=[]
    best=-1
    for alpha in (2.,8.,32.):
        for weight in (0.,.25,.5,1.):
            lut=table(alpha,weight)
            for threshold in (.4,.7,1.,1.4,1.8):
                report=lexical_report(dev,lut,threshold)
                row=dict(alpha=alpha,soda_weight=weight,threshold=threshold,**report)
                trace.append(row)
                if report['macro_f1']>best:
                    best=report['macro_f1']
                    chosen=row
    lut=table(chosen['alpha'],chosen['soda_weight'])
    held=lexical_report(observations('test'),lut,chosen['threshold'])
    selected={w:(label,values) for w,(label,s,values) in lut.items() if s>=chosen['threshold']}
    print('chosen',chosen,'test',held,len(selected),flush=True)
    report=dict(dev=chosen,test=held,lexemes=len(selected),configurations=len(trace))
    (ROOT/'calibration.json').write_text(json.dumps(report,indent=2)+'\n')
    return selected


def pack(selected):
    votes=defaultdict(Counter)
    for row in records('social'):
        if row['family']!='mood-direct':
            continue
        result=appraisal.cue(parse(multiline(row['input'])))
        if not result:
            continue
        hits=[w for w in result[1] if w in selected]
        if len(hits)==1:
            sign=selected[hits[0]][0]
            action={'negative':'support'}.get(row['target'],row['target'])
            votes[sign][action]+=1
    majority={k:counts.most_common(1)[0][0] for k,counts in votes.items() if sum(counts.values())>=3}
    print(votes,majority,flush=True)
    bot=open_chat('models/toolVSS-e56.zip',strategy='toolVSS')
    policy=bot.policy
    words=sorted(selected)
    supplement=dict(affect_words=np.array(words),affect_sign=np.array([selected[w][0] for w in words]),
                  affect_counts=np.array([selected[w][1] for w in words],dtype=np.int32),
                  affect_actions=np.array(sorted(majority.items())))
    np.savez_compressed(ROOT/'affect.npz',**supplement)
    policy.update(supplement)
    (ROOT/'response-votes.json').write_text(json.dumps(votes,indent=2)+'\n')
    save(policy,WORK/'toolVSS-e57.zip')


if __name__=='__main__':
    pack(calibrate())
