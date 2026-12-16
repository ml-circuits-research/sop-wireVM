"""Execute candidate tools on the input. Use labels only to select terminal outcomes."""
from collections import Counter, defaultdict
import csv
import json
import random
from pathlib import Path
from time import perf_counter
from cases import moods
from emotions import ROOT, WORK
from harvest import rows
from wirevm import VM, Refused, serialize, parse
from wirevm.converse import open_chat
from wirevm.tools import toolvss,conversation as c
from wirevm.tools.dialogue import turn
from wirevm.corpus import multiline

HEADER=['family','source','input','calls','output','decoded','target']
BOT=None


def joined(circuits):
    wires={}
    for i,sop in enumerate(circuits):
        VM(ctxt=wires,name=f's{i}').remember(sop)
    return serialize(wires.values())


def machine(sop,prior=(),index=0,history=None):
    return toolvss.begin(BOT.kb,sop,index=index,previous=prior,history=history,machine=c.ConversationVM)


def possible(sop,op):
    vm=machine(sop)
    for name,args in vm.candidates([op]):
        branch=vm.fork()
        try:
            branch.step(branch.call(name,**args))
        except Refused:
            continue
        for nxt,params in branch.candidates(c.NAMES):
            choice=branch.fork()
            try:
                choice.step(choice.call(nxt,**params))
                if any(w.type=='dialog.draft' for w in choice.wmem.values()):
                    vary,a=choice.candidates(['tool.vary'])[0]
                    choice.step(choice.call(vary,**a))
                ready,=[w for w in choice.wmem.values() if w.type=='dialog.ready']
                yield choice,ready
            except Refused:
                continue


def trace(sop,op,target,family,uid):
    for vm,ready in possible(sop,op):
        key=ready.get('text')
        if op=='tool.assess':
            if ready.get('group')!=target:
                continue
        elif target is None:
            if vm.trace[1].type!='tool.withhold' or vm.proof['reasoning']['status'] not in ('unknown','conflict','multiple'):
                continue
        elif target=='asserted':
            if vm.trace[1].type!='tool.ack':
                continue
        elif target!=key:
            continue
        for name in ('tool.say','tool.halt'):
            args=vm.candidates([name])[0][1]
            try:
                vm.step(vm.call(name,**args))
            except Refused:
                return None
        if not vm.halted:
            raise ValueError('unfinished')
        # Replay from the original syntax with no gold text or trial state.
        fresh=machine(sop)
        for call in vm.trace:
            if (call.type,dict(call.refs())) not in fresh.candidates(c.NAMES):
                raise ValueError('unavailable action')
            fresh.step(fresh.call(call.type,**dict(call.refs())))
        if fresh.circuit()!=vm.circuit() or fresh.proof!=vm.proof:
            raise ValueError('replay mismatch')
        out=serialize([fresh.wmem[i] for i in fresh.proof['output']])
        if op=='tool.topics' and fresh.proof['source'][1] not in key.split('?')[0].split():
            raise ValueError('unanchored word')
        return [family,uid,sop,serialize(fresh.trace),out,BOT.surfaces[key]['output'],target or 'withhold']


def inventory():
    groups=defaultdict(list)
    for i,uid,n,source,sop,t,g,nx,ny in rows(range(120)):
        if g!='follow' and len(groups[g])>=1200:
            continue
        if g!='follow' and ny>1:
            continue
        if 'syntax.' not in sop:
            continue
        groups[g].append((g,f'{i}/{uid}/{n}/{nx}/{ny}',sop,t))
    rng=random.Random(487)
    for g,part in groups.items():
        rng.shuffle(part)
        yield from part


def save(rows_,file):
    with (WORK/file).open('w',newline='') as out:
        wr=csv.writer(out,lineterminator='\n')
        wr.writerow(HEADER)
        for row in rows_:
            wr.writerow([v.replace('\n',' ') for v in row])


def build():
    global BOT
    BOT=open_chat(strategy='toolVSS')
    start=perf_counter()
    report={}
    for module in ['reason','social']:
        data=[]
        skips=Counter()
        totals=Counter()
        def add(sop,op,target,kind,uid):
            totals[kind]+=1
            row=trace(sop,op,target,kind,uid) if sop else None
            if row:
                data.append(row)
            else:
                skips[kind]+=1
        if module=='reason':
            facts=set()
            for kind,uid,ctx,q,target in json.loads((WORK/'train.json').read_text()):
                facts.update(ctx)
                ss=BOT.reader.read(ctx+[q])
                if not all(ss):
                    skips['unread']+=1
                    continue
                add(joined(ss),'tool.infer',target,kind,uid)
            for i,t in enumerate(sorted(facts)):
                add(joined(BOT.reader.read([t])),'tool.infer','asserted','statement',str(i))
        else:
            for i,(kind,t,group) in enumerate(moods('train')):
                add(joined(BOT.reader.read([t])),'tool.assess',group,'mood-'+kind,str(i))
            seen=set()
            for group,uid,sop,t in inventory():
                if sop in seen:
                    continue
                seen.add(sop)
                if group=='follow':
                    add(joined([sop]),'tool.topics',t,'follow',uid)
                else:
                    add(joined([sop]),'tool.assess',group,'social-'+group,uid)
        report[module]=dict(offered=totals,rejected=skips,accepted=Counter(row[0] for row in data),
                            distinct_inputs=len({row[2] for row in data}),distinct_outputs=len({row[5] for row in data}))
        save(data,module+'.csv')
        print(module,len(data),report[module],round(perf_counter()-start,2),flush=True)
    (ROOT/'prepared.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    build()
