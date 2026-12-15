"""E8 Step and Plan over mixed, executable calls. No generation or answer wording."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib
import json
import os
import sys
import time

from wirevm import corpus,datasets as d,search,VM,reading
from wirevm.model import Model
from wirevm.twires import load_tools
from reach import panel,extras,questions,root

work=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))/'e37'
work.mkdir(parents=True,exist_ok=True)
modules=['paired-recall','practice-values','dialogue-memory']+[
    f'skills-{name}-v1' for name in ('fields','updates','order','roles','relations')]


def memory(previous, current):
    earlier={}
    for i,c in enumerate(previous):
        VM(ctxt=earlier,name=f'p{i}').remember(c)
    # Remap identifiers per sentence with the VM's own reference-preserving operation.
    now={}
    for i,c in enumerate(current):
        VM(ctxt=now,name=f'c{i}').remember(c)
    vm=VM(ctxt=earlier,kb=d.KB,name='reply')
    vm.load(now.values())
    return vm


def hit(vm,gold):
    return (vm.halted and vm.origin[vm.answer_wire] in ('problem', *[t.id for t in vm.trace if t.type=='tool.ctx-find'])
            and not vm.answer_wire.startswith('q') and vm.words_of(vm.answer_wire)==[gold])


def label(vm,gold):
    # Targets are observable only to this training trace search and the evaluation metric.
    # Prefer a shorter path when one is available. The solver never sees these labels.
    def finish(branch,ids,prefix):
        for wid in ids:
            if branch.words_of(wid)!=[gold]:
                continue
            end=branch.fork()
            end.ctxt=dict(end.ctxt)
            call=('tool.halt',dict(answer=wid))
            end.step(end.call(call[0],**call[1]))
            if hit(end,gold):
                return prefix+[call]
    direct=finish(vm,vm.wmem,[])
    if direct:
        return direct
    for name,args in vm.candidates(['tool.ctx-find']):
        branch=vm.fork()
        made=branch.step(branch.call(name,**args))
        path=finish(branch,made,[(name,args)])
        if path:
            return path
    return None


def source():
    for name in modules:
        for uid,split,ts in corpus.load(name):
            assert ts[-1]['role']=='assistant' and ts[-2]['role']=='user'
            if len(ts[-1]['text'].split())!=1:
                continue
            past=tuple(c for t in ts[:-2] if t['role']=='user' for c in t['circuits'])
            current=tuple(ts[-2]['circuits'])
            gold=ts[-1]['text'].strip()
            assert all(past+current)
            yield name,split,past,current,gold


def roles():
    reader=reading.Readings('rvss')
    texts=sorted({s for facts,_,_,_ in panel() for s in facts+questions+extras})
    sop=dict(zip(texts,reader.read(texts),strict=True))
    for facts,question,gold,names in panel():
        statements=tuple(sop[t] for t in facts)
        q=(sop[question],)
        yield 'names/same_turn','test',(),statements+q,gold
        yield 'names/previous','test',statements,q,gold
        yield 'names/distractors','test',statements+tuple(sop[t] for t in extras),q,gold


def run(mode,seed):
    start=time.monotonic()
    assert mode in ('step','plan')
    for mod in ('maximum','remainder'):
        load_tools('wirevm.tools.'+mod)
    base=[r for r in d.load() if r['kind']!='deduction']
    menu=sorted({'tool.ctx-find'}|{name for r in base for name,_ in r['calls']})
    model=Model(names=menu,plan=mode=='plan',seed=seed)
    items=list(source())
    tests=list(roles())
    blocked={(past,cur) for _,s,past,cur,_ in items+tests if s!='train'}
    seen=set()
    training=defaultdict(Counter)
    examples=[]
    signature=hashlib.sha256()
    for name,split,past,cur,gold in items:
        if split=='test':
            tests.append((name,split,past,cur,gold))
        if split!='train':
            continue
        count=training[name]
        count['raw']+=1
        if (past,cur) in blocked or (past,cur) in seen:
            count['overlap_or_duplicate']+=1
            continue
        seen.add((past,cur))
        vm=memory(past,cur)
        path=label(vm,gold)
        if not path:
            count['no_path']+=1
            continue
        data=model.examples(vm,path)
        assert data and hit(vm,gold) and len(data)==len(path)
        count['lookup' if len(path)==2 else 'direct']+=1
        signature.update(repr((past,cur,path)).encode())
        examples.extend(data)
    for r in base:
        if r['split']!='train':
            continue
        vm=d.machine(r)
        data=model.examples(vm,d.from_json(r['calls']))
        assert data and search.same_answer(vm.answer,r['answer'])
        training['mix-v1'][r['kind']]+=1
        signature.update(repr(r['calls']).encode())
        examples.extend(data)
    print(mode,seed,len(examples),dict(training),round(time.monotonic()-start),flush=True)
    for epoch in range(1,11):
        model.fit(examples,epochs=1)
        print(mode,seed,'epoch',epoch,round(time.monotonic()-start),flush=True)
    tag=mode+'-'+str(seed)
    model.save(work/(tag+'.npz'))
    n=len(examples)
    del examples
    results=defaultdict(Counter)
    predictions=[]
    for name,_,past,cur,gold in tests:
        vm=memory(past,cur)
        path=label(vm,gold)
        model.solve(vm,max_steps=5)
        ok=hit(vm,gold)
        count=results[name]
        count['total']+=1
        count['correct']+=int(ok)
        count['halted']+=int(vm.halted)
        key='unavailable' if not path else ('direct' if len(path)==1 else 'lookup')
        count[key]+=1
        count[key+'_ok']+=int(ok)
        if key=='lookup':
            count['brought_target']+=int(any(vm.words_of(i)==[gold] for i in vm.wmem))
        predictions.append([name,key,ok,[str(t) for t in vm.trace]])
    for r in base:
        if r['split']=='train':
            continue
        vm=d.machine(r)
        ans=model.solve(vm,max_steps=5)
        results['mix/'+r['kind']+'/'+r['split']].update(total=1,correct=int(search.same_answer(ans,r['answer'])))
    (work/(tag+'-traces.json')).write_text(json.dumps(predictions))
    report=dict(mode=mode,seed=seed,train=training,train_steps=model.t,epochs=10,menu=menu,
                labeled_calls=n,trace_digest=signature.hexdigest(),results=results)
    (root/(tag+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(tag,'finished',round(time.monotonic()-start),flush=True)


if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]))
