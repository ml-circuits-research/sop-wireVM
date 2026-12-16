"""Fit the generic VSA policy by replaying checked conversation calls. No task ID is encoded."""
from collections import Counter
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

import numpy as np
from wirevm import parse,serialize
from wirevm.converse import open_chat
from wirevm.corpus import multiline
from wirevm.model import Model
from wirevm.tools import conversation as c, toolvss
from wirevm.tools.dialogue import commit,turn
from itertools import groupby
from emotions import ROOT
from archive import fixtures,records

POLICY=Model(names=c.NAMES,seed=48)
# The position vectors depend only on their index and the encoder size.
POLICY.enc.level=lru_cache(maxsize=512)(POLICY.enc.level)
BOT=open_chat(strategy='toolVSS')
CATALOG,QUERIES,OUTPUTS=fixtures()
BOT.surfaces.update({t:dict(output=t,sop=s) for t,s in OUTPUTS.items()})
BANK=dict(BOT.kb,catalog=CATALOG)
START=perf_counter()
DEPENDENCIES=['affect.csv','frames.csv','scope.csv','verdict.csv','wordnet31-nouns.zip','inference.csv','inference.sop']
BUNDLE=Path('models/toolVSS-e48.zip')


def machine(sop,index=0,history=None,previous=(),entries=None):
    return toolvss.begin(BANK,sop,index,history,entries,previous,machine=c.ConversationVM)


def canonical(sop):
    wires=parse(sop)
    ids={w.id:i for i,w in enumerate(wires)}
    return [(w.type,[(k,t,ids[v] if t=='ref' else v) for k,t,v in w.slots]) for w in wires]


def replay(vm,trace,expected):
    choices=[]
    for call in parse(multiline(trace)):
        menu=vm.candidates(c.NAMES)
        chosen=call.type,dict(call.refs())
        if chosen not in menu:
            raise ValueError((chosen,menu[:5]))
        if len(menu)>1:
            _,C,S=POLICY.enc.encode(vm,c.NAMES)
            choices.append((C.astype(np.float16),S,menu.index(chosen)))
        vm.step(call)
    if not vm.halted:
        raise ValueError('no final output')
    got=serialize([vm.wmem[k] for k in vm.proof['output']])
    if canonical(got)!=canonical(expected):
        raise ValueError((got,expected))
    return choices


def original():
    last=None
    for row in records('memory'):
        if last!=row['session']:
            previous,history=[],{}
            last=row['session']
        text=multiline(row['syntax'])
        vm=machine(text,int(row['turn']),history,previous)
        ex=replay(vm,row['calls'],multiline(row['output']))
        if row['task']=='note':
            previous=[text,commit(vm,history)]
        yield 'memory',ex,1
    for r in records('catalog'):
        visible=[pair.split('/') for pair in r['visible_fields'].split()]
        vm=machine(QUERIES[r['prompt']],index=2,entries=toolvss.attach(CATALOG,visible))
        field='address' if 'address' in r['prompt'] else 'city'
        key=CATALOG[visible[0][0]][field]+'.' if len(visible)==1 else BANK['clarify']
        yield 'catalog',replay(vm,r['plan'],OUTPUTS[key]),1


def grounded():
    for name in ('reason','social'):
        for row in records(name):
            # Use the already certified reading for rendering. Nothing below
            # enters the model until the tool has constructed that exact text.
            if row['decoded'] not in BOT.surfaces:
                surface=multiline(row['output']).replace('@answer.','@').replace('$answer.','$')
                BOT.surfaces[row['decoded']]=dict(output=row['decoded'],sop=surface)
            sop=multiline(row['input'])
            family=row['family']
            amount=8 if family.startswith('mood-') else 3 if family.startswith('social-') else 1
            yield family,replay(machine(sop),row['calls'],multiline(row['output'])),amount
            if name=='reason':
                # Present the same problem across a session, retaining the original labels.
                wires=parse(sop)
                partitions=[list(g) for _,g in groupby(wires,lambda w:w.id.rsplit('.',1)[0])]
                if len(partitions)==1:
                    continue
                history={}
                prev=[]
                for i,group in enumerate(partitions[:-1]):
                    text=serialize(group)
                    output=BOT.surfaces['Got it.']['sop']
                    history.update((w.id,w) for w in turn(text,2*i,'user'))
                    history.update((w.id,w) for w in turn(output,2*i+1,'assistant'))
                    prev=[text,output]
                idx=2*len(partitions)-2
                vm=machine(serialize(partitions[-1]),idx,history,prev)
                calls=row['calls'].replace('source=$u0 ','source=$u'+str(idx)+' ')
                yield 'history',replay(vm,calls,multiline(row['output'])),1


def save(path):
    buf=io.BytesIO()
    m=POLICY
    np.savez_compressed(buf,W=m.W,c=m.c,v=m.v,pi=m.pi,names=np.array(c.NAMES),
                        settings=np.array([m.enc.dim,m.W.shape[1],0,m.positions]))
    digest=lambda b:hashlib.sha256(b).hexdigest()
    with ZipFile('models/toolVSS.zip') as z:
        data={n:z.read(n) for n in z.namelist() if n not in ('step.npz','manifest.json')}
    data['step.npz']=buf.getvalue()
    deps=['worlds/dialogue/'+item for item in DEPENDENCIES]+['schemas/tools/conversation.sop']
    info=dict(strategy='toolVSS',format=2,sha256={k:digest(v) for k,v in data.items()},
              dependencies={key:digest(Path(key).read_bytes()) for key in deps})
    data['manifest.json']=json.dumps(info,sort_keys=True).encode()
    with ZipFile(path,'w') as out:
        for key,item in data.items():
            out.writestr(ZipInfo(key),item,compress_type=ZIP_DEFLATED)


def fit(bundle=BUNDLE,report=ROOT/'training.json'):
    ex=[]
    counts=Counter()
    n=0
    for stream in (grounded,original):
        for domain,choices,repeats in stream():
            counts[domain]+=1
            n+=len(choices)
            ex.extend(choices*repeats)
            if sum(counts.values())%3000==0:
                print(domain,sum(counts.values()),len(ex),round(perf_counter()-START,1),flush=True)
    prepared=perf_counter()-START
    for epoch in range(1,9):
        POLICY.fit(ex,epochs=1,batch=24)
        print('epoch',epoch,round(perf_counter()-START,1),flush=True)
    save(bundle)
    result=dict(exposures=counts,unweighted_decisions=n,weighted_decisions=len(ex),epochs=epoch,
                updates=POLICY.t,prepare_s=round(prepared,2),fit_s=round(perf_counter()-START-prepared,2),
                sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),bytes=bundle.stat().st_size)
    report.write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    fit()
