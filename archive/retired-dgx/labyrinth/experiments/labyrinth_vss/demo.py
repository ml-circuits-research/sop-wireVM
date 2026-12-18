"""Eight independent corpus examples. Reads only archived SOP from an isolated local cache."""
import argparse
import json
import os
from pathlib import Path


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',type=Path,required=True)
    ap.add_argument('--fixtures',type=Path,required=True)
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    os.environ['SOP_NLU_SYNTAX_MODEL']='en_core_web_lg'
    os.environ['WIREVM_CACHE']=str(args.fixtures.resolve())
    os.environ.pop('SOPLANG_NLU_ROOT',None)
    from wirevm.converse import open_chat, read_turns
    from wirevm.tools.labyrinth import execute
    bot=open_chat(args.model,strategy='labyrinthVSS')
    bot.explain=True
    rows=[]
    for case in json.loads((args.fixtures/'cases.json').read_text()):
        bot.reset()
        user, = read_turns([case['input']],reader=bot.reader)
        result=bot.respond(user)
        if result['status']!='complete':
            raise RuntimeError('offline demonstration could not read the output')
        replay=execute(bot.history[:-1],bot.policy.ops,[str(w) for w in bot.calls])
        if replay!=(result['sentences'],bot.evidence):
            raise RuntimeError('mismatched private replay')
        info=dict(case=case,result=result,trace=bot.explanation,
                  seen_as_training_reply=bot.policy.seen(result['text']))
        print('>',case['input'])
        print(' ',result['text'])
        if case['probe']:
            probe=bot.policy.plan(bot.history[:-1],target_literal=case['probe'])
            info['explicit_goal_probe']=dict(sentences=probe['sentences'],status=probe['status'],
                    observed=probe['explanation'].get('lexical_probe'))
            print('  [probe '+case['probe']+']',' '.join(probe['sentences']) or '[abstained]')
        rows.append(info)
    if args.out:
        args.out.parent.mkdir(exist_ok=True,parents=True)
        with args.out.open('x') as f:
            json.dump(rows,f,indent=2,ensure_ascii=False)
            f.write('\n')


if __name__=='__main__':
    main()
