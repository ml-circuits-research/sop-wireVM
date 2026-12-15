"""E38. Discover by execution against independent targets, then train E8 Step."""
import json,time,hashlib
from collections import Counter
from pathlib import Path
from spec import base,root,phrases,scenarios,prompts,owners,asks,render,values
from wirevm.tools.dialogue import machine,commit,NAMES
from wirevm.model import Model
from wirevm import search,serialize,parse

read=json.loads((base/'read.json').read_text())
cert=json.loads((base/'certified.json').read_text())
groups={}
for k,ts in phrases().items():
    variants={}
    for t in ts:
        if t in cert:
            variants.setdefault(cert[t]['output'],t)
    groups[k]=list(variants.values())
kb={'phrases':groups,'certified':cert}
out_sops={k:{cert[t]['sop'] for t in ts} for k,ts in groups.items()}


def canonical(output):
    from wirevm import VM
    wires={}
    VM(ctxt=wires,name='canonical').remember(output)
    ids={k:str(i) for i,k in enumerate(wires)}
    return tuple((w.type,tuple((k,t,ids[v] if t=='ref' else v) for k,t,v in w.slots)) for w in wires.values())


def expected(text):
    if text=='absent':
        return out_sops['scope']
    return out_sops[text] if text in groups else {read[text]}


def valid(vm,goal,update):
    if not vm.halted:
        return False
    missing=[w.get('reason') for w in vm.wmem.values() if w.type=='dialog.missing']
    if goal=='absent' and missing!=['absent']:
        return False
    if goal=='clarify' and missing!=['unresolved']:
        return False
    records=[(w.get('owner'),w.get('field'),w.get('content')) for w in vm.wmem.values() if w.type=='dialog.record']
    if records!=([update] if update else []):
        return False
    output=serialize([vm.wmem[k] for k in vm.proof['output']])
    return any(canonical(output)==canonical(s) for s in expected(goal))


def discover(vm,goal,update):
    # Only the candidate terminal circuit and session effects are compared to supervision.
    todo=[(vm,[])]
    while todo:
        nxt=[]
        for v,path in todo:
            for name,args in v.candidates(NAMES):
                child=v.fork()
                child.step(child.call(name,**args))
                calls=path+[(name,args)]
                if child.halted:
                    if valid(child,goal,update):
                        return calls
                elif len(calls)<7:
                    nxt.append((child,calls))
        todo=nxt


def build(n):
    started=time.monotonic()
    model=Model(names=NAMES,seed=1)
    examples,rows,counts=[],[],Counter()
    seen=set()
    def add(history,i,item,part,uid):
        t,goal,update=item
        vm=machine(kb,history,read[t],i)
        path=discover(vm,goal,update)
        counts[part+'_attempts']+=1
        if not path:
            counts[part+'_rejected']+=1
            return False
        pairs=model.examples(vm,path)
        assert pairs and valid(vm,goal,update)
        result=commit(vm,history)
        assert canonical(result) in [canonical(s) for s in expected(goal)]
        text=next(w.get('text') for w in vm.wmem.values() if w.type=='dialog.ready')
        assert canonical(result)==canonical(cert[text]['sop'])
        counts[part+'_verified']+=1
        examples.extend(pair for pair in pairs if len(pair[0])>1)
        rows.append((uid,part,i,t,read[t].replace('\n',' '),serialize(vm.trace).replace('\n',' '),
                     cert[text]['output'],result.replace('\n',' ')))
        return True
    for ix,(facts,qs) in enumerate(scenarios('train',n)):
        history={}
        uid=hashlib.sha256(repr(facts+qs).encode()).hexdigest()[:20]
        seen.add(tuple(t for t,_,_ in facts+qs))
        if all(add(history,i*2,x,'note',uid) for i,x in enumerate(facts)):
            for j,q in enumerate(qs):
                add(dict(history),len(facts)*2,q,'question',uid)
        if ix+1==1000:
            print('first 1000 scenarios',dict(counts),time.monotonic()-started,flush=True)
    for group,ts in prompts.items():
        for j,t in enumerate(ts[:-2]):
            add({},0,(t,group,None),'social',group+str(j))
    for k in list(values)[:-1]:
        for p in owners:
            for j,t in enumerate(asks[:3]):
                add({},0,(render(t,p,k),'absent',None),'absent',k+p+str(j))
    from export import publish
    header=['session','task','turn','prompt','syntax','calls','response','output']
    digest=publish('dialogue-memory-e38-v2',header,rows)
    report=dict(counts=counts,rows=len(rows),choices=len(examples),seconds=round(time.monotonic()-started,2),manifest=digest)
    print(report,flush=True)
    (root/'prepared.json').write_text(json.dumps(report,indent=2)+'\n')
    return model,examples,seen


def evaluate(model,seen):
    metrics={}
    for split in ('test','wording','value','combination','long'):
        counts=Counter()
        for facts,qs in scenarios(split,100):
            if tuple(t for t,_,_ in facts+qs) in seen:
                counts['overlap']+=1
                continue
            history={}
            valid_notes=True
            for i,(text,target,update) in enumerate(facts):
                v=machine(kb,history,read[text],i*2)
                model.solve(v,max_steps=7)
                counts['notes']+=1
                ok=valid(v,target,update)
                counts['note_ok']+=ok
                valid_notes &= ok
                if v.halted:
                    commit(v,history)
            hits=[]
            for text,target,_ in qs:
                v=machine(kb,history,read[text],len(facts)*2)
                model.solve(v,max_steps=7)
                hits.append(valid(v,target,None))
            counts['pairs']+=1
            counts['both']+=all(hits)
            counts['full']+=valid_notes and all(hits)
            counts['single']+=sum(hits)
        print(split,counts,flush=True)
        metrics[split]=counts
    for key,ts in prompts.items():
        c=Counter()
        for j,t in enumerate(ts):
            v=machine(kb,{},read[t],0)
            model.solve(v,max_steps=7)
            label='seen' if j<len(ts)-2 else 'unseen'
            c[label]+=1
            c[label+'_ok']+=valid(v,key,None)
        metrics[key]=c
    return metrics


if __name__=='__main__':
    start=time.monotonic()
    model,examples,seen=build(1000)
    for i in range(10):
        model.fit(examples,epochs=1)
        print('trained',i+1,round(time.monotonic()-start,1),flush=True)
    model.save(base/'step.npz')
    metrics=evaluate(model,seen)
    (root/'evaluation.json').write_text(json.dumps(metrics,indent=2)+'\n')
