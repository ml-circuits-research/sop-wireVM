"""Score actions on entire labeled comments and separately on the scoped diagnostics."""
from collections import Counter,defaultdict
import csv,json,sys
from pathlib import Path
from wirevm.converse import read_turns,open_chat
from wirevm.corpus import multiline
from cases import moods
from emotions import comments
from prepare_tone import ROOT,WORK
from compare import score,panel,soda,catalog
from evaluate import evaluate
from train import WORK as PRIOR

with (ROOT/'tone.csv').open() as f:
    TONES={a:r['class'] for r in csv.DictReader(f) for a in r['families'].split()}


def analyze(path,output=ROOT):
    bot=open_chat(path,strategy='toolVSS')
    totals=defaultdict(Counter)
    pairs=defaultdict(list)
    def turn(user,data,gold):
        bot.reset()
        reply=bot.respond(user)
        act=bot.explanation.get('act','')
        tone=TONES.get(act.split(':')[1] if act.startswith('join:') else act,'other')
        c=totals[data]
        c['total']+=1
        c['correct']+=int(tone==gold)
        c['empty']+=int(not reply['text'])
        c['unread']+=int(reply['status']=='clarified')
        if gold=='other':
            c['other']+=1
            c['polar_on_other']+=int(tone!='other')
        else:
            c['polar']+=1
            c['correct_sign']+=int(tone==gold)
            c['opposite']+=int(tone!=gold and tone!='other')
            c['uncommitted']+=int(tone=='other')
        c[gold+'-'+tone]+=1
        return tone==gold
    for _,text,s in comments('test'):
        turn(read_turns([text],reader=bot.reader)[0],'comments',s if s in ('positive','negative') else 'other')
    print(path.stem,totals['comments'],flush=True)
    with (ROOT.parent/'e57_affect/contrasts.csv').open() as f:
        for r in csv.DictReader(f):
            pairs[r['pair']].append(turn(dict(circuits=[multiline(r['sop'])]),'contrast',r['gold']))
    totals['contrast'].update(dict(pairs=len(pairs),both=sum(all(x) for x in pairs.values())))
    for k,t,s in moods('test'):
        turn(dict(circuits=bot.reader.read([t])),k,s if k=='direct' else 'other')
    totals['scripts'],_=score(bot,panel())
    totals['soda'],_=score(bot,soda())
    totals['catalog']=catalog(bot)
    print(totals['scripts'],totals['soda'],flush=True)
    (output/(path.stem+'.json')).write_text(json.dumps(totals,indent=2)+'\n')
    if path.parent==WORK:
        evaluate(path,path.stem,ROOT)


if __name__=='__main__':
    analyze(Path(sys.argv[1]))
