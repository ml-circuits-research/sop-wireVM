"""Frozen multi-turn diagnostic. The bot always consumes its own previous answers."""
import csv, json, sys, hashlib
from collections import Counter
from pathlib import Path
from wirevm.converse import open_chat,read_turns
from wirevm import textdata,parse
from wirevm.tools.conversation import topic_variants

ROOT=Path(__file__).parent
WORK=Path('../external-data/wirevm/e50')
BASE=Path('models/toolVSS-e48.zip')


def scripts():
    with (ROOT.parent/'e17_review/holdout.csv').open() as f:
        return [(r['session'],int(r['turn']),r['user']) for r in csv.DictReader(f)]


def run(path=BASE,tag='e48'):
    WORK.mkdir(parents=True,exist_ok=True)
    bot=open_chat(path,strategy='toolVSS')
    panel=scripts()
    sources=[s for _,_,t in panel for s in textdata.sentences(t)]
    readings=bot.reader.read(sources,jobs=6,chunk=20)
    if tag=='e48':
        possible={q for sop in readings if sop for w in parse(sop) if w.type=='syntax.nominal' for _,q in topic_variants(w)}
        bot.reader.read(sorted(possible),jobs=6,chunk=40)
    stats=Counter()
    actions=Counter()
    lines=[]
    for uid,n,t in panel:
        if n==1:
            bot.reset()
            used=set()
        inp=read_turns([t],reader=bot.reader)[0]
        if not all(inp['circuits']):
            stats['unread']+=1
            answer=''
            route=[]
        else:
            answer=bot.respond(inp)['text']
            route=[c.type[5:] for c in bot.calls]
        stats['attempts']+=1
        stats['empty']+=int(not answer)
        stats['questions']+=int('?' in answer)
        stats['repeated_in_session']+=int(bool(answer) and answer in used)
        actions[route[0] if route else 'no_action']+=1
        used.add(answer)
        lines.append([uid,n,t,answer,' '.join(route)])
    with (ROOT/(tag+'.csv')).open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['session','turn','user','reply','route'],*lines])
    result=dict(model=hashlib.sha256(path.read_bytes()).hexdigest(),counts=stats,first_call=actions,
                distinct=len({r[3] for r in lines if r[3]}))
    (ROOT/(tag+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)

if __name__=='__main__':
    run(*([Path(sys.argv[1]),sys.argv[2]] if len(sys.argv)>1 else []))
