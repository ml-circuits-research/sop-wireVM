"""Rank valid reformulations against near misses. No fitted threshold or new weights."""
from collections import Counter
import json

import numpy as np
from panel import ROOT, panel, read
from wirevm import VM, reading
from wirevm.converse import open_chat
from wirevm.model import Encoder
from wirevm.reply import ReplyFields
from wirevm.tools.answer_match import Claim, compare, meaning
from wirevm.tools.ontology import Inference

CORRECT = ('short','passive')
WRONG = ('actor','reversed','relation','negated')


def role_point(enc, value):
    # No answer key or witness enters the point. A fragment supplies the answer role only.
    if isinstance(value,Claim):
        fields = vars(value)
    elif isinstance(value,str):
        fields = {'actor':value}
    else:
        return None
    return enc.unit(sum(enc.atom('role:'+key)*enc.atom('value:'+str(v)) for key,v in fields.items()))


def vector(enc, mode, sop, lexicon):
    if mode=='roles':
        return role_point(enc,meaning(sop,lexicon))
    if mode=='fields':
        return enc.reply([sop])
    machine=VM()
    machine.load(sop)
    return enc.encode(machine,[])[2]


def rank(examples, circuit, obj, mode, lexicon):
    points={s:vector(obj,mode,c,lexicon) for s,c in circuit.items()}
    counts, total = Counter(), Counter()
    for uid,_,row in examples:
        a=points[row['reference']]
        if any(points[t] is None for t in row.values()):
            counts['unread']+=1
            continue
        sims={k:float(a @ points[t]/obj.dim) for k,t in row.items() if k!='reference'}
        total.update(sims)
        for k in CORRECT:
            counts[k+'_outranks_all'] += int(sims[k]>max(sims[n] for n in WRONG)+1e-6)
    return dict(counts=counts,mean_cosine={k:round(v/(len(examples)-counts['unread']),4)
                                        for k,v in total.items()})


def social(bot, obj, mode, lexicon):
    # Development-only family labels assigned when the phrase bank was created.
    bank=bot.kb['options']
    vectors=np.stack([vector(obj,mode,bot.surfaces[t]['sop'],lexicon) for _,t in bank])
    similarities=vectors @ vectors.T
    np.fill_diagonal(similarities,-np.inf)
    counts=Counter()
    for i,(label,_) in enumerate(bank):
        if sum(x==label for x,_ in bank)<2:
            continue
        order=np.argsort(-similarities[i])
        counts['eligible']+=1
        for k in (1,3,5):
            counts[str(k)]+=int(any(bank[j][0]==label for j in order[:k]))
    return counts


def evaluate():
    examples=list(panel())
    reader=read(examples)
    schema=reading.declared_schema()
    engine=Inference()
    bot=open_chat(strategy='toolVSS')
    report=dict(cases=len(examples),groups=len(set(e[0] for e in examples)),rank={},social={})
    for mode in ['state','fields','roles']:
        for dim in [1024,8192]:
            enc = ReplyFields(dim,schema) if mode=='fields' else Encoder(dim)
            key=f'{mode}-{dim}'
            report['rank'][key]=rank(examples,reader,enc,mode,engine.words)
            if mode!='roles':
                report['social'][key]=social(bot,enc,mode,engine.words)
            print(key,report['rank'][key],flush=True)
    outcomes={k:Counter() for k in CORRECT+WRONG}
    for uid,inputs,row in examples:
        evidence=engine.ask(inputs[:-1],inputs[-1])
        for k in outcomes:
            verdict=compare(reader[row['reference']],reader[row[k]],evidence,engine.words)
            outcomes[k][verdict]+=1
    report['grounded']=outcomes
    print(outcomes, report['social'])
    (ROOT/'scores.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    evaluate()
