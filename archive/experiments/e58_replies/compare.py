"""Compare execution policies on the exact same archived messages with independent session state."""
import csv,hashlib,json,gzip
from collections import Counter
from sources import ROOT,WORK
from wirevm.converse import open_chat,read_turns
from evaluate import panel,grade
from experiments.e49_controls.audit import catalog
from experiments.e57_affect.collect import WORK as PREVIOUS
from fit import save


def build():
    bot=open_chat(PREVIOUS/'toolVSS-e57.zip',strategy='toolVSS')
    policy={k:v for k,v in bot.policy.items() if k!='affect_map'}
    policy['guarded']=[1]
    save(policy,WORK/'toolVSS-e58.zip')


def load(which):
    return open_chat((PREVIOUS if which=='e57' else WORK)/('toolVSS-'+which+'.zip'),strategy='toolVSS')


def score(bot,turns):
    counts=Counter()
    texts=set()
    changes=[]
    for uid,n,user,tag in turns:
        if n==1:
            bot.reset()
            earlier=set()
            last=None
            action=None
        inp=read_turns([user],reader=bot.reader)[0] if isinstance(user,str) else dict(circuits=user['circuits'])
        got=bot.respond(inp)
        reply=got['text']
        act=bot.explanation.get('act','')
        counts['turns']+=1
        counts['empty']+=not reply
        counts['question']+='?' in reply
        counts['repeat']+=reply in earlier
        social=not act.startswith(('@','self-'))
        counts['consecutive_social']+=social and reply==last
        counts['same_action']+=act==action
        counts['unread']+=got['status']=='clarified'
        counts['guard']+=any('recent wording'==cause for _,cause in bot.explanation.get('refused',()))
        kind,ok=grade(tag,reply,bot)
        if kind:
            counts[kind]+=int(ok)
        texts.add(reply)
        earlier.add(reply)
        action,last=act,reply
        changes.append((uid,n,reply,act))
    counts['distinct']=len(texts)
    return counts,changes


def soda():
    with gzip.open(WORK/'sources.jsonl.gz','rt') as data:
        for row,raw in zip(csv.DictReader((ROOT/'panel.csv').open()),data,strict=True):
            assert hashlib.sha256(raw.rstrip('\n').encode()).hexdigest()==row['sha256']
            for i,t in enumerate(json.loads(raw),1):
                yield row['uid'],i,t,''


def run():
    build()
    report={}
    for group,fn in [('scripts',panel),('soda',soda)]:
        reports=report[group]={}
        rows=[]
        for tag in ['e57','e58']:
            bot=load(tag)
            counts,turns=score(bot,fn())
            reports[tag]=counts
            rows.append(turns)
            print(group,tag,counts,flush=True)
        with (ROOT/(group+'-changes.csv')).open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['session','turn','original','action','new','new_action'])
            for a,b in zip(*rows,strict=True):
                assert a[:2]==b[:2]
                if a!=b:
                    w.writerow([*a,*b[2:]])
    report['catalog']=catalog(load('e58'))
    (ROOT/'result.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run()
