"""Opt-in local CLI. The same learned goal map makes atomic and compound decisions."""
import argparse
from chat import Session,details
from navigate import begin,features,select,explore
from wirevm.converse import read_turns
from wirevm.tools import dialogue,transactions as tx


class Conversation(Session):
    def choose(self,sop,index,history):
        bot=self.bot
        root=begin(bot,sop,index,history,bot.previous,bot.entries)
        state,_=features(bot.model,root)
        ranks=dict(zip(self.classes,state@self.weights,strict=True))
        paths,_=explore(bot.model,root)
        return select(paths,[ranks],None)[2]

    def run(self,circuits,atomic=False):
        if not circuits or not all(circuits):
            return dict(text='',route='unread',selected=[],steps=[])
        bot=self.bot
        current=tx.scoped(circuits)
        decision=None if atomic else tx.compose(self.choose,circuits,bot.index,bot.history)
        if decision:
            history,steps,selected,output=decision
            start=bot.index
            bot.index+=len(circuits)+1
            bot.history=history
            route='composed'
        else:
            start=bot.index
            vm=self.choose(current,start,bot.history)
            if vm is not None:
                output=dialogue.commit(vm,bot.history)
                steps=selected=[vm]
            else:
                bot.history.update((w.id,w) for w in dialogue.turn(current,start,'user'))
                output=None
                steps=selected=[]
            bot.index+=2
            route='atomic'
        bot.previous=[current,output]
        parts=[bot.surfaces[tx.one(v,'dialog.ready').get('text')]['output'] for v in selected]
        return dict(text=' '.join(parts),circuits=[output] if output else [],route=route,selected=selected,
                    steps=steps,source_range=(start,bot.index-1))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--say',action='append')
    p.add_argument('--explain',action='store_true')
    p.add_argument('--atomic',action='store_true')
    args=p.parse_args()
    session=Conversation()
    messages=iter(args.say) if args.say else None
    while True:
        try:
            text=next(messages) if messages else input('You: ')
        except (EOFError,StopIteration):
            return
        if messages:
            print('You:',text)
        user,=read_turns([text],reader=session.bot.reader)
        r=session.run(user['circuits'],args.atomic)
        print('Bot:',r['text'] or '[abstained]',flush=True)
        if args.explain:
            print(' ',r['route'])
            for v in r['steps']:
                print(' ',details(v),' → '.join(c.type for c in v.trace),
                      'spoken' if v in r['selected'] else 'internal')


if __name__=='__main__':
    main()
