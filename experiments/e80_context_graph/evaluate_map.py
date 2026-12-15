"""Single-reference local CoQA diagnostic. No labels in the model call."""
import json,sys
from collections import Counter,defaultdict
import numpy as np
import torch

from data_coqa import HERE,CACHE,rows
from fit_memory import Batch,DEVICE,ARMS,SEED,restore
from memory_data import ACTIONS,inputs
from wirevm.tools import dialogue_space as space
from wirevm.tools.evidence_map import best_span
from experiments.e37_planning.export import publish

CONFIG={**ARMS,'no_history':(False,False),'no_structure':(True,False)}
ORIGIN={'no_history':'history','no_structure':'structure'}


def words(s):
    return [x for x in space.pieces(s) if x not in ('a','an','the')]


def score(s,gold):
    a,b=words(s),words(gold)
    if not a or not b:
        return (0.,0)
    return 2*sum((Counter(a)&Counter(b)).values())/(len(a)+len(b)),int(a==b)


def ceiling(doc,gold):
    # An optimal nonempty interval begins and ends on a reference token.
    b=words(gold)
    if not b:
        return 0.
    need=Counter(b)
    best=max(score(w,gold)[0] for w in ACTIONS[1:4])
    for i,u in enumerate(doc):
        if u not in need:
            continue
        have=Counter()
        hits=0
        for j in range(i,len(doc)):
            n=j-i+1
            if 2*len(b)<=best*(len(b)+n):
                break
            v=doc[j]
            if v in need:
                have[v]+=1
                if have[v]<=need[v]:
                    hits+=1
                    best=max(best,2*hits/(len(b)+n))
                    if best==1.:
                        return best
    return best


@torch.inference_mode()
def predict(net,doc,qs,flags,check=False):
    kind,bounds,maps=net(doc,qs,*flags)
    if check and qs.shape[1]>1:
        n=max(1,qs.shape[1]//2)
        early=net(doc,qs[:,:n],*flags)
        for x,y in zip((kind[:,:n],bounds[:,:n],maps[:,:,:n]),early):
            torch.testing.assert_close(x,y,rtol=1e-4,atol=1e-4)
    a,b=best_span(bounds)
    return torch.stack((kind.argmax(-1),a,b,maps[-1].argmax(-1)),-1)[0].tolist()


def predictions(arm):
    branch=ORIGIN.get(arm,arm)
    net=restore(branch)
    data=Batch('validation',ARMS[branch][1],DEVICE)
    out=[]
    for i in range(len(data.length)):
        doc,q,_=data.get([i])
        out.append(predict(net,doc,q,CONFIG[arm],check=True))
    # No raw text or answer labels in this temporary archive.
    (CACHE/('pred-'+arm+'.json')).write_text(json.dumps(out))


def read(arm):
    return json.loads((CACHE/('pred-'+arm+'.json')).read_text())


def render(story,spans,p):
    action,start,end,_=p
    if action==0:
        return space.quote(story,spans,start,end)[0]
    return '' if action==4 else ACTIONS[action]


def pair(a,b):
    d=np.asarray(a)-np.asarray(b)
    rng=np.random.default_rng(SEED)
    reps=np.concatenate([rng.choice(d,(500,len(d)),replace=True).mean(1) for _ in range(40)])
    return [float(d.mean()),*np.quantile(reps,[.025,.975]).tolist()]


def report(arms,final=False):
    dataset=rows('validation')
    annotations=np.load(CACHE/'tokens-validation'/'target.npy')
    pred={k:read(k) for k in arms}
    ledger=[]
    bounds=[]
    group=defaultdict(list)
    for i,row in enumerate(dataset):
        source=row['source']
        story=row['story']
        _,spans,qs=inputs(story,row['questions'])
        reference=row['answers']['input_text']
        doc=words(story)
        assert all(len(p[i])==len(qs)==len(reference) for p in pred.values())
        for j,gold in enumerate(reference):
            label,_,_,lo,hi=map(int,annotations[i,j])
            top=ceiling(doc,gold)
            bounds.append(top)
            for arm,est in pred.items():
                k,l,r,peak=est[i][j]
                s=render(story,spans,est[i][j])
                f,exact=score(s,gold)
                assert f<=top+1.e-9
                hit=int(lo<=peak<=hi) if lo>=0 else -1
                evidence=int(lo<=l<=r<=hi) if lo>=0 and k==0 else -1
                group[arm].append((i,j,source,f,exact,hit,k,label,evidence))
                ledger.append((i,j,source,arm,label,k,round(f,8),exact,hit,evidence,round(top,8)))
    out={'conversations':len(dataset),'turns':len(bounds),'ceiling_micro':float(np.mean(bounds)),
         'ceiling_below_one':sum(x<1 for x in bounds),'arms':{},'differences':{}}
    series={}
    for arm,items in group.items():
        bydoc=defaultdict(list)
        domains=defaultdict(list)
        for i,j,src,f,*_ in items:
            bydoc[i].append(f)
            domains[src].append(f)
        first=[x[0] for x in bydoc.values()]
        later=[np.mean(x[1:]) for x in bydoc.values() if len(x)>1]
        values=[np.mean(x) for x in bydoc.values()]
        series[arm]=dict(all=values,first=first,later=later)
        stats=dict(macro=float(np.mean(values)),micro=float(np.mean([x[3] for x in items])),
                   first=float(np.mean(first)),later=float(np.mean(later)),later_docs=len(later),
                   by_domain_micro={k:float(np.mean(v)) for k,v in sorted(domains.items())},
                   exact=sum(x[4] for x in items),abstain=sum(x[6]==4 for x in items),
                   zero_overlap_answered=sum(x[3]==0 and x[6]!=4 for x in items),
                   evidence_hits=sum(x[5]==1 for x in items),evidence_total=sum(x[5]>=0 for x in items),
                   quotes=sum(x[6]==0 for x in items),quotes_in_evidence=sum(x[8]==1 for x in items),
                   gold_quotes=sum(x[7]==0 for x in items),
                   gold_quote_f1=float(np.mean([x[3] for x in items if x[7]==0])))
        out['arms'][arm]=stats
        print(arm,stats,flush=True)
    for a,b in [('history','current'),('structure','history'),('history','no_history'),
                ('structure','no_structure'),('structure','current')]:
        if a in group and b in group:
            contrasts={k:pair(series[a][k],series[b][k]) for k in ('all','first','later')}
            out['differences'][a+' minus '+b]=contrasts
            print(a,b,contrasts,flush=True)
    if final:
        out['manifest']=publish('toolVSS/evidence-map-v1',
            ['doc','turn','domain','branch','reference_type','prediction_type','f1','exact',
             'peak_in_support','quote_in_support','ceiling'],ledger)
        (HERE/'measurement.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1]=='score':
        report(sys.argv[2:] or list(CONFIG),not sys.argv[2:])
    else:
        for arm in sys.argv[1:]:
            predictions(arm)
            print('predicted',arm,flush=True)
