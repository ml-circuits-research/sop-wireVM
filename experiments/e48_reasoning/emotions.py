"""Induce an inspectable word table from the public GoEmotions training labels only."""
from collections import Counter,defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import re

from wirevm.reading import Readings

ROOT = Path(__file__).parent
WORK = Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))/'e48'
DATA = Path(os.getenv('GOEMOTIONS','../external-data/goemotions'))
TABLE = Path('worlds/dialogue/affect.csv')
SHA = '7951440944924ac61b6e2f9a2a3c715834005c40'
WORD = re.compile(r"[a-z]+(?:'[a-z]+)?")


def fetch():
    import urllib.request
    DATA.mkdir(parents=True,exist_ok=True)
    pins=json.loads((ROOT/'goemotions.json').read_text())
    for name,digest in pins.items():
        path=DATA/name
        if not path.exists():
            urllib.request.urlretrieve('https://raw.githubusercontent.com/google-research/google-research/'+SHA+'/goemotions/data/'+name,path)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(name)


def comments(split):
    names=(DATA/'emotions.txt').read_text().splitlines()
    groups=json.loads((DATA/'sentiment_mapping.json').read_text())
    classes={v:k for k,values in groups.items() for v in values}
    with (DATA/(split+'.tsv')).open() as source:
        for line in source:
            text,labels,uid=line.rstrip('\n').split('\t')
            moods={classes.get(names[int(x)],'neutral') for x in labels.split(',')}
            yield uid,text,next(iter(moods)) if len(moods)==1 else 'mixed'


def induce():
    counts=defaultdict(Counter)
    for uid,text,mood in comments('train'):
        for word in set(WORD.findall(text.lower())):
            counts[word][mood]+=1
    with TABLE.open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['word','sign','positive','negative','other','total'])
        for word,values in sorted(counts.items()):
            n=sum(values.values())
            p,m=values['positive'],values['negative']
            if len(word)>=3 and n>=12 and max(p,m)/n>=0.55 and max(p,m)>=3*min(p,m):
                writer.writerow([word,'positive' if p>m else 'negative',p,m,n-p-m,n])


if __name__=='__main__':
    fetch()
    induce()
    WORK.mkdir(parents=True,exist_ok=True)
    labels={r['word'] for r in csv.DictReader(TABLE.read_text().splitlines())}
    reader=Readings('rvss')
    texts=sorted({t for _,t,_ in comments('test')})
    print(len(labels),len(texts),flush=True)
    reader.read(texts,jobs=6,chunk=160)
    print('test readings cached',flush=True)
