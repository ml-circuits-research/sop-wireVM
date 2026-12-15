"""Immutable counterfactual diagnostic. Reuse the existing E48 test adjective lists only."""
import csv,itertools
from pathlib import Path
from cases import TEST_AFFECT
from wirevm.reading import Readings

ROOT=Path(__file__).parent


def cases():
    for i,(a,b) in enumerate(itertools.product(TEST_AFFECT['positive'],TEST_AFFECT['negative'])):
        for j,frame in enumerate(['I was {}, but now I am {}.','I felt {} before, but I feel {} now.']):
            for left,right,gold in [(a,b,'negative'),(b,a,'positive')]:
                yield f'{i}-{j}',frame.format(left,right),gold


if __name__=='__main__':
    rows=list(cases())
    r=Readings('rvss')
    readings=r.read([row[1] for row in rows],jobs=5,chunk=15)
    with (ROOT/'contrasts.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['pair','text','gold','sop'])
        for row,sop in zip(rows,readings,strict=True):
            w.writerow([*row,(sop or '').replace('\n',' ')])
