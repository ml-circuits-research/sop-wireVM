"""Score the packaged strategy with a common session interface, no routing hints from test labels."""
from collections import Counter
import json,random,copy
from pathlib import Path
from wirevm.converse import open_chat
from spec import scenarios,base
from pilot import read
from run import cases,test,catalog,d
from train import work,root

def msg(sop):
    return dict(role='user',circuits=[sop])


def main():
    bot=open_chat(strategy='toolVSS')
    scores=Counter()
    for i,(prompt,visible,target,field) in enumerate(cases(test)):
        bot.reset()
        bot.attach_results({k:catalog[k] for k,_ in visible},visible)
        response=bot.respond(msg(d['query'][prompt]))
        if i%3==0:
            triple=True
        action='disambiguate' if len(visible)>1 else ('reuse' if visible[0][1]==field else 'lookup')
        actions=[w.type for w in bot.calls]
        expected=None if len(visible)>1 else (visible[0][0],field)
        hit=(response['text']==target and 'tool.'+action in actions and bot.evidence==expected)
        scores['attempts']+=1
        scores['inspect']+=int('tool.inspect' in actions)
        scores['abstained']+=int(not response['text'])
        scores[action]+=int(hit)
        triple &= hit
        if i%3==2:
            scores['all_three']+=int(triple)
    results=dict(catalog=scores)
    print('catalog',scores,flush=True)
    for split in ['test','value','wording','long']:
        count=Counter()
        for facts,qs in scenarios(split,100):
            bot.reset()
            for t,_,_ in facts:
                bot.respond(msg(read[t]))
            answers=[]
            for t,target,_ in qs:
                branch=copy.copy(bot)
                branch.history=dict(bot.history)
                result=branch.respond(msg(read[t]))
                answers.append(result['text']==target and branch.evidence is not None)
            count['pairs']+=1
            count['both']+=all(answers)
            count['correct']+=sum(answers)
        results[split]=count
        print(split,count,flush=True)
    stats=Counter()
    for line in (base.parent/'e39/pairs.jsonl').read_text().splitlines():
        i,uid,n,hist,_,cur,target,_=json.loads(line)
        if i<120:continue
        bot.reset()
        bot.previous=hist
        bot.index=2
        response=bot.respond(msg(cur))
        stats['n']+=1
        stats['picked']+=any(c.type=='tool.pick' for c in bot.calls)
        stats['exact']+=response['text']==bot.surfaces[target]['output']
    results['soda']=stats
    print(stats,flush=True)
    (root/'evaluation.json').write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':
    main()
