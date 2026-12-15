"""Re-run the published E53 probes with the current candidate and its E64 extension."""
import csv,io
from wirevm.toolvss import ToolChat
from wirevm.corpus import multiline
from wirevm.tools import utterance
from wirevm import parse
from experiments.e63_support.assemble import build
from survey import ROOT,WORK


def run():
    bots=[ToolChat(io.BytesIO(build())),ToolChat(WORK/'toolVSS-e64.zip')]
    with (ROOT.parent/'e53_chat/current-probes.csv').open() as f,(ROOT/'review-probes.csv').open('w') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['prompt','greeting_allowed','farewell_allowed','event_tense','e63','e63_action','e64','e64_action'])
        for row in csv.DictReader(f):
            sop=multiline(row['sop'])
            wires=parse(sop)
            event=utterance.event(wires)
            fields=[row['prompt'],utterance.courtesy(wires,'greeting'),utterance.courtesy(wires,'farewell'),
                    event['tense'] if event else '']
            for bot in bots:
                bot.reset()
                result=bot.respond(dict(circuits=[sop]))
                fields.extend([result['text'],bot.explanation['act']])
            writer.writerow(fields)


if __name__=='__main__':
    run()
