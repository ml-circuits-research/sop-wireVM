"""Compare complete scenario draws to the pre-extraction generator at d146bef1."""
from hashlib import sha256
from dataclasses import astuple
from clients import samples, supporting
from revision_clients import examples
from pathlib import Path
import json


def check():
    expected=Path(__file__).with_name('generation.txt').read_text().splitlines()
    streams=[('core',samples()),('support',supporting()),
             ('editor',(astuple(e) for e in examples())),
             ('paired',(astuple(e) for e in examples(familiar_test=True)))]
    for (name,rows),prior in zip(streams,expected,strict=True):
        h=sha256()
        for i,row in enumerate(rows,1):
            h.update(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()+b'\n')
        current=f'{name} {i} {h.hexdigest()}'
        print(current)
        if prior!=current:raise ValueError('Scenario generation changed for '+name)


if __name__=='__main__':check()
