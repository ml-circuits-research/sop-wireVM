"""Blind sample selected without consulting any outcome or diagnosis."""
from collections import Counter
from hashlib import sha256
import json

from listen import run
from episodes import HERE, WORK, record
from verify_dialogues import deliver, read, ask_text


def sample():
    available=[e for e in record('test')[2] if e.group=='new' and e.novel]
    count=Counter()
    chosen=[]
    for e in sorted(available,key=lambda x:sha256(x.uid.encode()).digest()):
        if count[e.name[0]]>=12:
            continue
        count[e.name[0]]+=1
        chosen.append(e.uid)
        if len(chosen)==64:
            break
    assert len(chosen)==64
    return chosen


def visible(tables,result):
    final=deliver(tables,result)[0]
    turns=result['track']
    return [(step['user'],ask_text(step['ask']) if i<len(turns)-1 else final)
            for i,step in enumerate(turns)]


if __name__=='__main__':
    chosen=sample()
    model=json.loads((HERE/'selection.json').read_text())['threshold']
    tables,rows,_=read('test')
    bank={e.uid:t for e,m,t in rows}
    jobs=[(uid,visible(tables,bank[uid]['current']),visible(tables,bank[uid][model])) for uid in chosen]
    run('transfer',jobs)
