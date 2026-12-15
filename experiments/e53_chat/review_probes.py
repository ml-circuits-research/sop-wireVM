"""Report eligibility and tense on reviewer prompts independently of any learned decision."""
from pathlib import Path
from wirevm import parse
from wirevm.reading import Readings
from wirevm.tools import focus
import csv

texts=["I'll do it later.",'I worked this morning.','I need a break.','I do not need a break.',
       'I won the race.','I went there yesterday.','Good morning!','See you later!']


def run():
    with Path(__file__).with_name('review-probes.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['prompt','greeting_eligible','farewell_eligible','event_tense','sop'])
        for t,sop in zip(texts,Readings('rvss').read(texts),strict=True):
            wires=parse(sop)
            anchor=focus.event(wires)
            w.writerow([t,focus.eligible(wires,'greet'),focus.eligible(wires,'bye'),
                        (anchor or {}).get('tense',''),sop.replace('\n',' ')])


if __name__=='__main__':
    run()
