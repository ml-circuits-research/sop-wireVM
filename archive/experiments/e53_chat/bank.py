"""Collect the active speech-tool vocabulary, keeping the original source IDs."""
import csv,os
from pathlib import Path
from wirevm import textdata
from wirevm.tools import focus

ROOT=Path(__file__).parent
WORK=Path(os.getenv('E53_WORK','../external-data/wirevm/e53'))
FORMS=ROOT.parent/'e52_audit/forms.csv'
SOCIAL=ROOT.parent/'e51_moves/phrases.csv'


def build():
    forms=list(csv.DictReader(FORMS.open()))
    reserved={r['text'] for r in forms}
    lines=[]
    for r in csv.DictReader(SOCIAL.open()):
        group,t=r['group'],r['text']
        if group in {'next','reflect','identity','abilities'} or t in reserved:
            continue
        if group in {'greet','bye'} and ('?' in t or len(textdata.sentences(t))>1):
            continue
        if group=='greet' and not set(t.lower().strip('.!?').split())&focus.WORDS['greeting']:
            continue
        if group in {'support','positive','interested','celebrate','difficult','ack','listen','understand'} and '?' in t:
            continue
        lines.append((group,'any',r['source']+':'+r['rank'],t,r['circuits']))
    for r in forms:
        lines.append((r['group'],r['tense'],r['uid'],r['text'],r['circuits']))
    with (ROOT/'bank.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['group','tense','source','text','circuits'])
        w.writerows(lines)


if __name__=='__main__':
    build()
