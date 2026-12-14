"""Validate saved syntax and flag shared user utterances in practice and evaluation."""
import csv
import json
from pathlib import Path
import sys
from wirevm import corpus
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/'e11_scale'))
from data_check import verify


def norm(s):
    return ' '.join(s.casefold().split()).strip(' .?!')


if __name__=='__main__':
    with (root/'cases.csv').open() as f:
        test={norm(t['user']):i for i,t in enumerate(csv.DictReader(f),1)}
    out={}
    for name in sys.argv[1:]:
        c=verify(name)
        c['overlap']=sorted({test[norm(t['text'])] for _,split,ts in corpus.load(name) if split=='train'
                              for t in ts if t['role']=='user' and norm(t['text']) in test})
        out[name]=c
    print(json.dumps(out,indent=2))
