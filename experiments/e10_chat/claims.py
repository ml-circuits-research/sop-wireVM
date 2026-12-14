"""Flag possible live-access claims for review. These lexical cues are not runtime checks."""
import csv
from pathlib import Path
import re
from wirevm import corpus

cue = re.compile(r"\b(?:currently|in your area|near you|current (?:time|temperature|forecast|price)|"
                 r"latest (?:news|updates?|forecast|reports?|results?)|"
                 r"(?:I|we) (?:can|will) (?:book|call|send|look up|track|reserve)|tomorrow|yesterday)\b", re.I)


def flagged():
    for item,s,ts in corpus.load('everyday-spacy-v1'):
        if s=='train':
            for i,t in enumerate(ts):
                match=cue.search(t['text'])
                if t['role']=='assistant' and match:
                    yield [item,i,match.group(),ts[i-1]['text'],t['text']]


if __name__=='__main__':
    with Path(__file__).with_name('claims.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['item','turn','cue','user','reply'])
        writer.writerows(flagged())
