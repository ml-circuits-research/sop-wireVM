"""DS36 controls on the unchanged E42 policy, with E38's exact 100 unseen-form sessions."""
import copy,json,hashlib
from pathlib import Path
from collections import Counter
from spec import scenarios,base,render,asks,notes
from wirevm.converse import open_chat
from wirevm.tools import toolvss,dialogue

ROOT=Path(__file__).parent
READ=json.loads((base/'read.json').read_text())
MODEL=Path('models/toolVSS.zip')


def clone(bot):
    new=copy.copy(bot)
    new.history=dict(bot.history)
    new.previous=list(bot.previous)
    return new


def forced(bot,sop,write):
    vm=toolvss.begin(bot.kb,sop,bot.index,bot.history,previous=bot.previous)
    actions=['resolve','note'] if write else ['resolve','recall','select']
    for op in actions+['vary','say','halt']:
        matches=vm.candidates(['tool.'+op])
        if len(matches)!=1:
            return '',op
        name,args=matches[0]
        vm.step(vm.call(name,**args))
    text=next(w.get('text') for w in vm.wmem.values() if w.type=='dialog.ready')
    bot.previous=[sop,dialogue.commit(vm,bot.history)]
    bot.index+=2
    bot.evidence=next((w.get('origin') for w in vm.wmem.values() if w.type=='dialog.row'),None)
    return bot.surfaces[text]['output'],'ok'


def project(bot,sop):
    vm=toolvss.begin(bot.kb,sop,bot.index)
    wid,=vm.step(vm.call('tool.resolve',source='u'+str(bot.index)))
    w=vm.wmem[wid]
    return w.type,w.get('owner'),w.get('field'),w.get('content')


def learned(bot,sop):
    out=bot.respond({'role':'user','circuits':[sop]})
    return out['text'],(bot.calls[0].type if bot.calls else 'none')


def run():
    model=open_chat(MODEL,strategy='toolVSS')
    results={}
    conditions=['baseline','reader_repair','canonical','ideal_lookup',
                'force_questions','force_writes','ideal_plan']
    for mode in conditions:
        counts=Counter()
        for facts,questions in scenarios('wording',100):
            bot=clone(model)
            bot.reset()
            for text,_,(who,k,v) in facts:
                s=READ[text]
                correct=project(bot,s)==('dialog.claim',who,k,v)
                counts['projected_statements']+=int(correct)
                if mode=='canonical' or (mode=='reader_repair' and not correct):
                    s=READ[render(notes[0],'My' if who=='user' else 'Your',k,v)]
                if mode in ('ideal_plan','force_writes'):
                    _,status=forced(bot,s,True)
                else:
                    _,status=learned(bot,s)
                written=any(w.type=='dialog.record' and w.get('owner')==who and w.get('field')==k
                            and w.get('content')==v for w in bot.history.values())
                counts['correct_stored']+=int(written)
                if not written:
                    counts['write_miss_'+status]+=1
            hits=[]
            for (text,target,_),who in zip(questions,['user','assistant'],strict=True):
                branch=clone(bot)
                s=READ[text]
                correct=project(branch,s)==('dialog.query',who,k,None)
                counts['projected_queries']+=int(correct)
                if mode=='canonical' or (mode=='reader_repair' and not correct):
                    s=READ[render(asks[0],'My' if who=='user' else 'Your',k)]
                items=[w for w in branch.history.values() if w.type=='dialog.record'
                       and w.get('owner')==who and w.get('field')==k]
                counts['latest_present']+=int(bool(items) and items[-1].get('content')+'.'==target)
                if mode=='ideal_lookup':
                    # Oracle over available records only. Cannot repair a failed write.
                    branch.history={i:w for i,w in branch.history.items() if w.type!='dialog.record'
                                    or (items and w.id==items[-1].id)}
                if mode in ('ideal_plan','force_questions'):
                    answer,action=forced(branch,s,False)
                else:
                    answer,action=learned(branch,s)
                ok=answer==target and branch.evidence is not None
                hits.append(ok)
                if not ok:
                    counts['query_miss_'+action]+=1
            counts['pairs']+=1
            counts['both']+=int(all(hits))
            counts['single']+=sum(hits)
        results[mode]=counts
        print(mode,counts,flush=True)
    report=dict(model=hashlib.sha256(MODEL.read_bytes()).hexdigest(),
                readings=hashlib.sha256((base/'read.json').read_bytes()).hexdigest(),results=results)
    (ROOT/'memory.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run()
