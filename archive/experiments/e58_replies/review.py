"""Compare the rebuilt distribution against the frozen E48 responses, independently of E54."""
import csv
from sources import ROOT,WORK
from evaluate import evaluate,blind
from wirevm.converse import open_chat,read_turns


def probes(model):
    bot=open_chat(model,strategy='toolVSS')
    with (ROOT.parent/'e53_chat/current-probes.csv').open() as prompts, (ROOT/'probes.csv').open('w') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['prompt','greeting_eligible','farewell_eligible','event_tense','choice','response'])
        for row in csv.DictReader(prompts):
            bot.reset()
            text=row['prompt']
            reply=bot.respond(read_turns([text],reader=bot.reader)[0])
            writer.writerow([text,row['greeting_eligible'],row['farewell_eligible'],row['event_tense'],
                             bot.explanation.get('act'),reply['text']])


if __name__ == '__main__':
    model=WORK/'toolVSS-e58.zip'
    evaluate(model,'e58',ROOT)
    blind('e58',ROOT,580013)
    probes(model)
