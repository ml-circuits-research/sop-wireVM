"""Generate intent fixtures. Only the reader supplies request circuits."""
from pathlib import Path
import csv, json, sys
from wirevm.reading import read,reader_name

HERE=Path(__file__).resolve().parent
def table(name):
    with (HERE/(name+'.csv')).open() as stream:return list(csv.DictReader(stream))

def identity(schedule='templates'):
    schedule=table(schedule)
    for bucket in table('identity'):
        names=bucket['names'].split()
        places=bucket['places'].split()
        for i,name in enumerate(names):
            for j,edge in enumerate(table('relations')):
                args=dict(role=edge['first'],second=edge['secondary'],name=name,
                    other=names[(i+1+j%(len(names)-1))%len(names)],
                    town=places[(i+j)%len(places)],place=places[(i+j+1)%len(places)])
                for turn,item in enumerate(schedule):
                    yield dict(split=bucket['split'],session=f'{i}-{j}',turn=turn,op=item['op'],
                        text=item['question'].format(**args),args=args,pattern=item['question'])

def materialize(rows):
    if reader_name()!='rvss':raise ValueError(reader_name())
    rows=list(rows)
    texts=list(dict.fromkeys(r['text'] for r in rows))
    circuits=dict(zip(texts,read(texts,jobs=8),strict=True))
    for row in rows:
        print(json.dumps(dict(row,syntax=circuits[row['text']]),ensure_ascii=False))

if __name__=='__main__':materialize(identity('implicit' if '--implicit' in sys.argv else 'templates'))
