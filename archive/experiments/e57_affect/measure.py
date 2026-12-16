import csv,json,sys
from collections import Counter,defaultdict
from pathlib import Path
from wirevm.converse import open_chat
from wirevm.corpus import multiline
from cases import moods
from collect import ROOT,LABELS
from evaluate import panel,grade
from wirevm.converse import read_turns


def run(path):
    bot=open_chat(path,strategy='toolVSS')
    details=[]
    pairs=defaultdict(list)
    results=defaultdict(Counter)
    def turn(t,sop,kind,gold):
        bot.reset()
        reply=bot.respond({'circuits':[sop]})['text']
        cue=bot.explanation.get('appraisal',{})
        act=bot.explanation['act']
        sign=LABELS.get(act,'other')
        actual=sign==gold
        results[kind]['attempts']+=1
        results[kind]['correct']+=actual
        results[kind]['polarity']+=sign!='other'
        results[kind]['cue']+=bool(cue)
        results[kind]['empty']+=not reply
        details.append([kind,t,gold,act,reply,cue.get('word'),cue.get('sign'),cue.get('comments')])
        return actual
    for r in csv.DictReader((ROOT/'contrasts.csv').open()):
        pairs[r['pair']].append(turn(r['text'],multiline(r['sop']),'contrast',r['gold']))
    results['contrast'].update({'pairs':len(pairs),'both':sum(all(x) for x in pairs.values())})
    for kind,t,sign in moods('test'):
        turn(t,bot.reader.read([t])[0],kind,sign if kind=='direct' else 'other')
    for i,j,t,target in panel():
        if j==1:
            bot.reset()
            used=set()
        a=bot.respond(read_turns([t],reader=bot.reader)[0])['text']
        kind,passed=grade(target,a,bot)
        if kind:
            results['panel'][kind]+=int(passed)
        results['panel']['empty']+=not a
        results['panel']['questions']+='?' in a
        results['panel']['repeat']+=a in used
        used.add(a)
    print(results,flush=True)
    (ROOT/(path.stem+'.json')).write_text(json.dumps(results,indent=2)+'\n')
    with (ROOT/(path.stem+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['kind','prompt','gold','action','text','cue','sign','comments'])
        w.writerows(details)


if __name__=='__main__':
    for path in sys.argv[1:]:
        run(Path(path))
