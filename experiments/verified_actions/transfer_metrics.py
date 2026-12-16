"""Stratified paired uncertainty. Repeated decisions stay with the source dialogue."""
from collections import Counter
import json
import numpy as np
from verify_dialogues import read,counts
from episodes import HERE

OUTCOMES = ('clean','success','wrong','wrong_shown','repeated','questions','stop')
MODEL = json.loads((HERE/'selection.json').read_text())['threshold']


def important(e):
    return e.novel and e.group in ('new','development')


def contrast(rows,a,b):
    rng=np.random.default_rng(731)
    n=len(rows)
    bootstrap=np.zeros((10000,len(OUTCOMES)))
    macro=[]
    for service in sorted(set(e.name[0] for e,_,_ in rows)):
        delta=np.array([[m[a][k]-m[b][k] for k in OUTCOMES] for e,m,t in rows if e.name[0]==service])
        macro.append(delta.mean(0))
        for i in range(0,10000,500):
            ids=rng.integers(len(delta),size=(500,len(delta)))
            bootstrap[i:i+500]+=delta[ids].sum(1)/n
    return {k:dict(mean=round(float(np.mean([m[a][k]-m[b][k] for _,m,t in rows])),6),
                   macro=round(float(np.mean(macro,axis=0)[i]),6),
                   ci=np.percentile(bootstrap[:,i],[2.5,97.5]).round(6).tolist())
            for i,k in enumerate(OUTCOMES)}


def group(rows,interval=False):
    scores={str(k):counts(rows,k) for k in ('current','required',MODEL,'guarded')}
    if interval:
        scores['guarded_against_current']=contrast(rows,'guarded','current')
        scores['against_current']=contrast(rows,MODEL,'current')
        scores['against_required']=contrast(rows,MODEL,'required')
    return scores


def report():
    _,rows,noise=read('test')
    subsets=dict(unseen=[r for r in rows if important(r[0])],
                 fresh=[r for r in rows if r[0].group=='new' and r[0].novel],
                 seen=[r for r in rows if r[0].group=='seen' and r[0].novel],
                 pilot=[r for r in rows if r[0].group=='pilot'],all=rows)
    stats={key:group(subset,key in ('unseen','fresh','all')) for key,subset in subsets.items()}
    def kind(e):
        if len(e.turns)==1:
            return 'complete'
        return 'multiple' if any(len(asked)>1 for asked,_,_ in e.turns) else 'single'
    stats['structure']={}
    for cat in ('complete','single','multiple'):
        subset=[r for r in subsets['unseen'] if kind(r[0])==cat]
        cells=group(subset)
        for k in ('current','required',MODEL,'guarded'):
            cells[str(k)]['clean_recorded']=sum(m[k]['clean'] and not m[k]['synth']
                                                for e,m,t in subset)
        stats['structure'][cat]=cells
    stats['services']={s:group([r for r in subsets['unseen'] if r[0].name[0]==s])
                       for s in sorted(set(r[0].name[0] for r in subsets['unseen']))}
    stats['social']={str(k):dict(Counter(s[k] for uid,s in noise)) for k in noise[0][1]}
    for key in subsets:
        print(key,'n',len(subsets[key]))
        for k in ('current','required',str(MODEL),'guarded'):
            print(k,*[stats[key][k][v] for v in ('clean','success','wrong','wrong_shown','repeated','stop','paired','pairs','holding','controls','synth')])
    print('social',stats['social'])
    print('paired CIs',stats['unseen']['against_current'])
    for k,s in stats['services'].items():
        print(k,s['current']['n'],*[s[arm][m] for arm in ('current',str(MODEL)) for m in ('clean','wrong')])
    (HERE/'results.json').write_text(json.dumps(stats,indent=2)+'\n')


if __name__=='__main__':
    report()
