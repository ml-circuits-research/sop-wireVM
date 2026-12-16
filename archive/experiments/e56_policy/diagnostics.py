"""Inspect feature support, script overlap and context dependence without changing the model."""
import csv,json,sys
from collections import Counter
from examples import ROOT,WORK,norm
from fit import archive_examples,records
from evaluate import panel
from wirevm.converse import read_turns,open_chat
from wirevm.tools import utterance,chat,toolvss,routing
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.textdata import sentences


def overlap():
    inputs={r['prompt'] for r in records('memory')}|{r['prompt'] for r in records('catalog')}
    inputs.update(t for _,_,ctx,q,_ in json.loads((WORK.parent/'e48/train.json').read_text()) for t in [q,*ctx])
    inherited={norm(t) for t in inputs}
    scripts=list(panel())
    sops={r['input'] for domain in ('social','persona') for r in archive_examples(domain)}
    held={norm(t) for _,_,t,_ in scripts}
    return dict(held_exact_overlap_legacy=sorted(inherited&held),new_distinct_sops=len(sops))


def run(model):
    bot=open_chat(model,strategy='toolVSS')
    audit=[]
    repeats=Counter()
    previous={}
    for i,j,t,target in panel():
        if j==1:
            bot.reset()
            last=''
        user=read_turns([t],reader=bot.reader)[0]
        answer=bot.respond(user)['text']
        if answer==last and answer:
            repeats['same_as_previous']+=1
        last=answer
        if target in ('positive','negative'):
            wires=parse(user['circuits'][-1])
            audit.append(dict(session=i,text=t,desired=target,projected=utterance.affect(wires),
                              observed=bot.explanation['affect'],act=bot.explanation['act'],answer=answer))
    report=dict(contrast=audit,repeats=repeats,overlap=overlap())
    (ROOT/(model.stem+'-diagnostic.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(repeats,report['overlap'])
    for a in audit:
        print(a['desired'],a['projected'],a['text'],a['act'])


if __name__=='__main__':
    from pathlib import Path
    run(Path(sys.argv[1]))
