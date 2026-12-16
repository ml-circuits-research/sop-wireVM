"""Compare final decisions and reply changes on the fixed E60 and E62 audits."""
import json
from collections import Counter
from wirevm.converse import open_chat,read_turns
from emotions import comments
from fit_support import ROOT,WORK,COMMENTS,thanks_ids,TAG
import measure,measure_tone


def gratitude(path):
    bot=open_chat(path,strategy='toolVSS')
    annotated=thanks_ids('test')
    c=Counter()
    for uid,text,_ in comments('test'):
        bot.reset()
        bot.respond(read_turns([text],reader=bot.reader)[0])
        hint=bot.explanation.get('intent',{}).get('action')=='thanks'
        choice=bot.explanation.get('act')=='thanks'
        group='gratitude' if uid in annotated else 'other'
        c[group]+=1
        c[group+'_proposal']+=int(hint)
        c[group+'_reply']+=int(choice)
    return c


if __name__=='__main__':
    path=WORK/(TAG+'.zip')
    measure_tone.analyze(path,ROOT)
    measure.run(path,ROOT)
    result={p.stem:gratitude(p) for p in (COMMENTS/'toolVSS-e62.zip',path)}
    print(result,flush=True)
    (ROOT/'gratitude.json').write_text(json.dumps(result,indent=2)+'\n')
