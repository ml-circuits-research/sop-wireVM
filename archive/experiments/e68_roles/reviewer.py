"""Separate reader evidence, structural permission, intent proposal and executed call."""
import csv
import io
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import utterance
from wirevm.toolvss import ToolChat
from experiments.e66_reactions.assemble_reactions import build as control
from experiments.e67_events.assemble_events import build as parent
from experiments.e68_roles.assemble_roles import build, ROOT


def main():
    with (ROOT.parent/'e53_chat/current-probes.csv').open() as f:
        rows=list(csv.DictReader(f))
    with (ROOT/'reviewer.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['model','input','verb','auxiliary','negation','event_tense','structural_greet','structural_bye',
                    'intent_proposal','top_three','chosen','output'])
        for tag,data in [('e66',control('e63')),('e67',parent()),('e68',build()),('e68b',build(pooled=True))]:
            bot=ToolChat(io.BytesIO(data))
            for r in rows:
                sop=multiline(r['sop'])
                wires=parse(sop)
                event=utterance.event(wires)
                fields=[' '.join(v for wire in wires for v in wire.all(key)) for key in ['verb','auxiliary','negation']]
                bot.reset()
                reply=bot.respond(dict(circuits=[sop]))
                trace=bot.explanation
                top=' '.join(k for k,_ in trace['ranking'][:3])
                w.writerow([tag,r['prompt'],*fields,(event or {}).get('tense'),
                            utterance.eligible(wires,'greet'),utterance.eligible(wires,'bye'),
                            trace.get('intent',{}).get('action'),top,trace['act'],reply['text']])


if __name__=='__main__':
    main()
