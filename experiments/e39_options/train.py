"""E39. Selection among all certified conversational alternatives. No tone or intent labels as input."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json,time,random,hashlib
import numpy as np
from wirevm.tools.options import start,NAMES
from wirevm.model import Model
from wirevm import serialize
from pilot import kb,canonical,cert,groups
from data import work,root

# Merge exact surface duplicates and recover the original choice for equivalent punctuation.
bank=[(g,t) for g,ts in groups.items() for t in ts]
surfaces=[cert[t]['output'] for _,t in bank]
assert len(set(surfaces))==len(surfaces)
encoder=Model(names=NAMES,seed=1)


def prepare(item):
    i,uid,n,hist,text,cur,target,group=item
    variants=list(bank)
    random.Random(f'{i}/{uid}/{n}').shuffle(variants)
    vm=start(dict(kb,options=variants),cur,hist)
    opening=vm.candidates(NAMES)
    assert len(opening)==1
    name,args=opening[0]
    vm.step(vm.call(name,**args))
    calls,C,S=encoder.enc.encode(vm,NAMES)
    indices=[surfaces.index(cert[vm.proof[p['source']]]['output']) for name,p in calls]
    assert sorted(indices)==list(range(len(bank)))
    gold=surfaces.index(cert[target]['output'])
    label=indices.index(gold)
    name,args=calls[label]
    vm.step(vm.call(name,**args))
    while not vm.halted:
        choices=vm.candidates(NAMES)
        assert len(choices)==1 and len(vm.trace)<4
        name,args=choices[0]
        vm.step(vm.call(name,**args))
    output=serialize([vm.wmem[k] for k in vm.proof['output']])
    assert canonical(output)==canonical(cert[target]['sop'])
    return C.astype(np.float16),S,label,indices,serialize(vm.trace).replace('\n',' ')


def grade(predictions,gold):
    trials=Counter()
    correct=Counter()
    for actual,wanted in zip(predictions,gold):
        family=bank[wanted][0]
        trials[family]+=1
        correct[family]+=int(bank[actual][0]==family)
    return dict(n=len(gold),exact=int(sum(a==b for a,b in zip(predictions,gold))),
                family=sum(correct.values()),by_family=correct,counts=trials)


def main():
    start_time=time.monotonic()
    rows=[json.loads(line) for line in (work/'pairs.jsonl').read_text().splitlines()]
    train=[r for r in rows if r[0]<120]
    held=[r for r in rows if r[0]>=120]
    assert len(train)==10136 and len(held)==1630
    # Derange histories across sessions. Keep the same messages, candidate order and targets.
    shuffled=list(held)
    shuffled=held[len(held)//2:]+held[:len(held)//2]
    for i,row in enumerate(held):
        j=i
        while shuffled[j][1]==row[1]:
            j=(j+1)%len(held)
        shuffled[i],shuffled[j]=shuffled[j],shuffled[i]
    assert all(a[1]!=b[1] for a,b in zip(held,shuffled))
    changed=[r[:3]+[other[3]]+r[4:] for r,other in zip(held,shuffled)]
    examples=[]
    checks=[]
    records=[]
    with ProcessPoolExecutor(6) as pool:
        for ix,(C,S,label,indices,calls) in enumerate(pool.map(prepare,train+held+changed,chunksize=20)):
            if ix<len(train):
                examples.append((C,S,label))
                row=train[ix]
                records.append([row[0],row[1],row[2],calls,row[6],surfaces[indices[label]]])
            else:
                checks.append((C,S,label,indices))
            if (ix+1)%2000==0:print('executed',ix+1,round(time.monotonic()-start_time,2),flush=True)
    from export import publish
    digest=publish('dialogue-options-soda-e39-v1',['module','item','prompt_turn','calls','source_reply','decoded'],records)
    model=Model(names=NAMES,seed=1)
    gold=[indices[label] for _,_,label,indices in checks[:len(held)]]
    common=Counter(surfaces.index(cert[r[6]]['output']) for r in train).most_common(1)[0][0]
    for epoch in range(1,6):
        model.fit(examples,epochs=1)
        print('epoch',epoch,round(time.monotonic()-start_time,2),flush=True)
    model.save(work/'step.npz')
    predictions=[]
    for C,S,label,indices in checks:
        logits=model.forward(C.astype(np.float32),S)[2]
        predictions.append(indices[int(logits.argmax())])
    n=len(held)
    report=dict(train=len(train),choices=len(bank),train_manifest=digest,
        frequent=grade([common]*n,gold),step=grade(predictions[:n],gold),
        shuffled=grade(predictions[n:],gold),
        changed_history=sum(r[3]!=b[3] for r,b in zip(held,changed)),
        changed_choice=sum(a!=b for a,b in zip(predictions[:n],predictions[n:])))
    print(report,flush=True)
    (root/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    (work/'predictions.json').write_text(json.dumps(predictions))


if __name__=='__main__':
    main()
