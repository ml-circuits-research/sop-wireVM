"""Keep the original E48 proof and E49 catalog checks when evaluating the new policy."""
from collections import Counter
import sys,json
from pathlib import Path
from benchmark import msg,judged
from cases import moods
from emotions import WORK
from experiments.e49_controls.audit import catalog
from wirevm.converse import open_chat


def run(path):
    bot=open_chat(path,strategy='toolVSS')
    report={'catalog':catalog(bot)}
    for session in (False,True):
        hits=Counter()
        for family,group,context,q,answer in json.loads((WORK/'test.json').read_text()):
            if session and not context:
                continue
            bot.reset()
            if session:
                for t in context:
                    msg(bot,[t])
            response=msg(bot,[q] if session else [*context,q])
            hits['queries']+=1
            hits['evidence_match']+=int(judged(bot,response,answer))
            hits['empty']+=not response
            hits['wrong_assertion']+=bool(response and response!=answer and any(w.type=='tool.answer' for w in bot.calls))
        report['session' if session else 'single']=hits
        print(hits,flush=True)
    for k in ('direct','scope'):
        hits=Counter()
        for kind,t,a in moods('test'):
            if k!=kind:
                continue
            bot.reset()
            got=msg(bot,[t])
            group=next((w.get('group') for w in bot.history.values() if w.type=='dialog.ready'),None)
            mapped={'support':'negative','ack':'confirm','difficult':'negative','celebrate':'positive'}.get(group,group)
            hits['correct_group']+=mapped==a
            hits['n']+=1
        report[k]=hits
    print(report,flush=True)
    Path(__file__).with_name(Path(path).stem+'-controls.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run(sys.argv[1])
