"""Exercise session lookup with the source turns intact. Never supply expected values to a tool."""
from collections import Counter
from pathlib import Path
import csv,copy,json,sys
from spec import scenarios
from wirevm import parse,serialize,VM
from wirevm.converse import open_chat
from wirevm.tools import chat,session,dialogue,toolvss

ROOT=Path(__file__).parent
BASE='models/toolVSS-e48.zip'
SPLITS=['test','wording','value','combination','long']


def input_sop(sop):
    graph={}
    VM(ctxt=graph,name='s0').remember(sop)
    return serialize(graph.values())


def run(model=None):
    forced=not model
    bot=open_chat(model or BASE,strategy='toolVSS')
    if forced:
        bot.machine=chat.ChatVM
        chat.install(bot.kb,(ROOT.parent/'e53_chat/bank.csv').read_bytes())
    texts=sorted({s for split in SPLITS for facts,qs in scenarios(split,100) for s,_,_ in facts+qs})
    cache=dict(zip(texts,bot.reader.read(texts,jobs=8,chunk=100)))
    failures=[]
    report={}
    for split in SPLITS:
        counts=Counter()
        for case,(facts,questions) in enumerate(scenarios(split,100)):
            bot.reset()
            sources={}
            for i,(t,_,(owner,field,value)) in enumerate(facts):
                sources[owner,field]='u'+str(bot.index)
                if forced:
                    vm=toolvss.begin(bot.kb,input_sop(cache[t]),bot.index,bot.history,machine=chat.ChatVM)
                    options=chat.take(vm,'listen','u'+str(bot.index))
                    wid=next(k for k in options if vm.wmem[k].get('group')=='ack')
                    chat.perform(vm,'ack',wid)
                    dialogue.commit(vm,bot.history)
                    bot.index+=2
                else:
                    answer=bot.respond(dict(circuits=[cache[t]]))
                    counts['empty_at_write']+=not answer['text']
                counts['statements']+=1
            field=facts[0][2][1]
            hits=[]
            for (t,target,_),owner in zip(questions,('user','assistant'),strict=True):
                answer=''
                source=None
                if forced:
                    base=toolvss.begin(bot.kb,input_sop(cache[t]),bot.index,bot.history,machine=chat.ChatVM)
                    ref,=chat.take(base,'consult','u'+str(bot.index))
                    if base.wmem[ref].type=='dialog.reference':
                        ready,=chat.take(base,'remind',ref)
                        try:
                            chat.finish(base,ready)
                            answer=bot.surfaces[base.wmem[ready].get('text')]['output']
                            source=base.proof['source']
                        except chat.Refused:
                            counts['uncertified']+=1
                    else:
                        counts['missing']+=1
                else:
                    branch=copy.copy(bot)
                    branch.history=dict(bot.history)
                    branch.kb=dict(bot.kb)
                    answer=branch.respond(dict(circuits=[cache[t]]))['text']
                    source=branch.evidence
                    counts['selected']+=branch.explanation.get('act')=='@consult'
                cited=bool(source and source[0]==sources[owner,field] and source[1] in bot.history and
                           source[1] in bot.history[source[0]].all('member') and source[2:]==(owner,field))
                hits.append(answer==target and cited)
                if not hits[-1]:
                    failures.append([split,case,t,target,answer,source])
                counts['questions']+=1
                counts['answers']+=int(answer==target)
                counts['certified_with_source']+=int(hits[-1])
            counts['pairs']+=1
            counts['both']+=int(all(hits))
        report[split]=counts
        print(split,counts,flush=True)
    tag='forced' if forced else Path(model).stem
    with (ROOT/(tag+'-failures.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['split','session','question','target','answer','evidence'])
        w.writerows(failures[:100])
    (ROOT/(tag+'.json')).write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run(*sys.argv[1:])
