"""Primary outcome: all three actions and decoded replies right under a fixed request."""
from collections import Counter
import json,time,hashlib,random
from wirevm import Refused,serialize
from wirevm.tools.route import begin,NAMES
from wirevm.model import Model
from prepare import root,work,prompts
from pilot import canonical
from export import publish

raw=(work/'fixtures.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==json.loads((root/'fixtures.json').read_text())['sha256']
d=json.loads(raw)
catalog={f'k.{i}':r for i,r in enumerate(d['catalog'])}
fields=['address','city']
kb=dict(catalog=catalog,fields=fields,clarify=d['clarify'],certified={k:dict(sop=v) for k,v in d['outputs'].items()})
keys=list(catalog)
random.Random(2001).shuffle(keys)
train,test=keys[:-100],keys[-100:]
assert not set(train)&set(test)


def cases(keys):
    for i,key in enumerate(keys):
        other=next(x for x in keys[i+1:]+keys[:i] if all(catalog[key][f]!=catalog[x][f] for f in fields))
        field=fields[i%2]
        prompt=prompts[4*(i%2)+(i//2)%4]
        other_field=fields[1-i%2]
        for visible in [[(key,field)],[(key,other_field)],[(key,field),(other,field)]]:
            expected=catalog[key][field]+'.' if len(visible)==1 else d['clarify']
            yield prompt,visible,expected,field


def legal(v):
    return v.candidates(NAMES)


def take(vm,c):
    name,args=c
    vm.step(vm.call(name,**args))


def outcome(vm,target,field,visible):
    if not vm.halted:
        return False
    output=serialize([vm.wmem[i] for i in vm.proof['output']])
    key=next(w.get('text') for w in vm.wmem.values() if w.type=='dialog.ready')
    source=(visible[0][0],field) if len(visible)==1 else None
    return (key==target and canonical(output)==canonical(d['outputs'][target])
            and vm.proof.get('source')==source)


def discover(vm,expected,field,visible):
    opening=legal(vm)
    assert len(opening)==1
    take(vm,opening[0])
    assert len(legal(vm))==3
    accepted=[]
    for c in legal(vm):
        v=vm.fork()
        try:
            take(v,c)
        except Refused:
            continue
        path=opening+[c]
        while not v.halted:
            choices=legal(v)
            assert len(choices)==1 and len(path)<4
            take(v,choices[0])
            path.append(choices[0])
        if outcome(v,expected,field,visible):
            accepted.append(path)
    # Equal evidence and identical verified answer: prefer fewer catalog reads.
    return min(accepted,key=lambda p:sum(name=='tool.lookup' for name,_ in p))


def main():
    start=time.monotonic()
    rows=[]
    examples=[]
    model=Model(names=NAMES,seed=1)
    for prompt,visible,target,field in cases(train):
        sop=d['query'][prompt]
        vm=begin(kb,sop,visible)
        path=discover(vm.fork(),target,field,visible)
        pairs=model.examples(vm,path)
        assert pairs and outcome(vm,target,field,visible)
        examples.extend(p for p in pairs if len(p[0])>1)
        rows.append([prompt,' '.join(k+'/'+f for k,f in visible),serialize(vm.trace).replace('\n',' ')])
    digest=publish('dialogue-route-e41-v1',['prompt','visible_fields','plan'],rows)
    print('prepared',len(examples),time.monotonic()-start,flush=True)
    model.fit(examples,epochs=10)
    model.save(work/'step.npz')
    counts=Counter()
    with (work/'runs.jsonl').open('w') as file:
        for i,(prompt,visible,target,field) in enumerate(cases(test)):
            if i%3==0:
                triple=True
            vm=begin(kb,d['query'][prompt],visible)
            # Test inference does not receive the target, the expected action, or its cost.
            model.solve(vm,max_steps=4)
            want='disambiguate' if len(visible)>1 else 'reuse' if visible[0][1]==field else 'lookup'
            ok=outcome(vm,target,field,visible)
            counts['response']+=ok
            hit=ok and vm.trace[1].type=='tool.'+want
            counts[want]+=hit
            counts[field]+=hit
            triple &= hit
            if i%3==2:
                counts['triples']+=triple
            file.write(json.dumps(serialize(vm.circuit()))+'\n')
    report=dict(records_train=len(train),records_test=len(test),train_turns=len(rows),test_turns=len(test)*3,
                seconds=round(time.monotonic()-start,2),correct=counts,manifest=digest)
    print(report)
    (root/'results.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
