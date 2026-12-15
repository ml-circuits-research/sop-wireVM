"""Report eligibility and tense on reviewer prompts independently of any learned decision."""
from pathlib import Path
from wirevm import parse
from wirevm.reading import Readings
from experiments.e53_chat import legacy
from wirevm.tools import utterance
import csv

texts=["I'll do it later.",'I worked this morning.','I need a break.','I do not need a break.',
       'I won the race.','I went there yesterday.','Good morning!','See you later!']


def run(api,filename):
    with Path(__file__).with_name(filename).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['prompt','greeting_eligible','farewell_eligible','event_tense','sop'])
        for t,sop in zip(texts,Readings('rvss').read(texts),strict=True):
            wires=parse(sop)
            anchor=api.event(wires)
            w.writerow([t,api.eligible(wires,'greet'),api.eligible(wires,'bye'),
                        (anchor or {}).get('tense',''),sop.replace('\n',' ')])


if __name__=='__main__':
    run(legacy,'review-probes.csv')
    run(utterance,'current-probes.csv')
