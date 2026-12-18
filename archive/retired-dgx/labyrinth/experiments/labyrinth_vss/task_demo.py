"""Same public chat, supplied task. No future answer available at the first decision."""
import os
import argparse
from pathlib import Path
import json


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',type=Path,required=True)
    ap.add_argument('--fixtures',type=Path,required=True)
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    os.environ.update(SOP_NLU_SYNTAX_MODEL='en_core_web_lg',WIREVM_CACHE=str(args.fixtures.resolve()))
    os.environ.pop('SOPLANG_NLU_ROOT',None)
    from wirevm.converse import open_chat,read_turns
    from wirevm.tools.labyrinth.grounded import Field
    from .grounded import fit
    bot=open_chat(args.model,strategy='labyrinthVSS')
    bot.explain=True
    policy=fit()['learned']
    outcomes=[]
    def respond(text):
        reply=bot.respond(read_turns([text],reader=bot.reader)[0])
        return dict(input=text,reply=reply,trace=bot.explanation,evidence=bot.evidence)
    for value, expected in [('Red.','Chocolate.'),('Blue.','Vanilla.'),('No.',"I don't know.")]:
        bot.reset()
        # A source revision changes a previously common field to two different values.
        field=Field('flavour',(('Vanilla',),('Vanilla',)),(('Chocolate',),('Vanilla',)))
        bot.attach_task(fields=[field],goals=['flavour'],options=['Red','Blue'],navigator=policy)
        ask=respond('Okay.')
        pending=bot.task
        if not pending or not pending.waiting or ask['reply']['text']!='Which one?':
            raise AssertionError('expected a question before observing the choice')
        unknown=respond('Green.')
        if bot.task is not pending or unknown['reply']['status']!='abstained':
            raise AssertionError('unknown choice must not mutate the pending task')
        done=respond(value)
        if done['reply']['text']!=expected or bot.task is not None:
            raise AssertionError(done)
        print(ask['reply']['text'],value,done['reply']['text'])
        outcomes.append([ask,unknown,done])
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open('x') as f:
            json.dump(outcomes,f,indent=2,ensure_ascii=False)
            f.write('\n')


if __name__=='__main__':
    main()
