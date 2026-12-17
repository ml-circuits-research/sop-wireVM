"""Read only the 240 paired, 12-turn dialogues. No grammar-labelled requests."""
import json,sys
from recipes import *
from wirevm.reading import Readings

def panel():
    from transfer import paired,start
    cases=list(paired())
    assert len(cases)==240 and all(len(g['texts'])==12 for g in cases)
    sentences=sorted(set(t for g in cases for t in g['texts']))
    syntax=dict(zip(sentences,Readings('rvss').read(sentences,jobs=4),strict=True))
    for g in cases:
        yield dict(**g,initial_world=start(g).dump(),syntax=[syntax[t] for t in g['texts']])

if __name__=='__main__':
    if sys.argv[1]=='paired':
        for g in panel():print(json.dumps(g))
    elif sys.argv[1]=='control':
        with (EXTRA/'identity'/'manifest.csv').open() as f:
            first=next(csv.DictReader(f))
        stamps=[first['schema'],first['menu']]
        for g in supplements(stamps,('dev',)):
            for r in g: print(json.dumps(r))
