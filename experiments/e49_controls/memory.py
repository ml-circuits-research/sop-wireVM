"""Trace loss of prior user statements in the explicit intervention across turns."""
from collections import Counter
import json
from audit import ROOT,MODEL,WORK,open_chat,msg,judged


def audit(mode):
    score=Counter()
    examples=[]
    bot=open_chat(MODEL,strategy='toolVSS')
    bot.keep_unanswered=mode!='original'
    for task,gid,facts,q,gold in json.loads((WORK/'test.json').read_text()):
        if task!='join':
            continue
        world=[x[:x.index(' is ')]+' is a mammal.' if ' is ' in x and not x.endswith(' bicycle.') else x for x in facts]
        bot.reset()
        utterances=[]
        missing=False
        for fact in world:
            index=bot.index
            response=msg(bot,[fact])
            if not response:
                score['empty_intermediate']+=1
            if index==bot.index:
                missing=True
                score['discarded']+=1
            utterances.append([fact,response])
        got=msg(bot,[q])
        score['n']+=1
        if judged(bot,got,gold):
            score['correct']+=1
        else:
            status=bot.explanation.get('reasoning',{}).get('status','not_called')
            score['failed_'+status]+=1
            score['failed_after_loss']+=int(missing)
            if len(examples)<3:
                examples.append(dict(utterances=utterances,question=q,expected=gold,actual=got,
                                     status=status,actions=[w.type for w in bot.calls]))
    (ROOT/(mode+'.json')).write_text(json.dumps(dict(scores=score,examples=examples),indent=2)+'\n')
    print(score)


if __name__=='__main__':
    import sys
    audit(sys.argv[1])
