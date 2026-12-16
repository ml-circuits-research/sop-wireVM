"""Read the frozen out-of-context panel as whole utterances using the deployment reader."""
from pathlib import Path
import os
import json
from outcomes import fetch
from prefixes import sha, source, READER, Readings

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['ENTRYDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())
MODES = ('immediate','anticipation')
POPULATIONS = ('dev','test','soda')


def load(path):
    return json.loads(path.read_bytes())


def isolated():
    meta = load(HERE.parent/'e75_persona/sample.json')
    records = list(fetch('persona-sample',meta['sha']))
    assert len(records)==meta['n']==5000
    return [(row['uid'],[(row['text'],None),(None,None)]) for row in records]


def corpus(split):
    if split=='soda':
        return source('test')[0],isolated()
    return source(split)


if __name__=='__main__':
    ds = isolated()
    texts = [turns[0][0] for _,turns in ds]
    reader = Readings('rvss')
    assert reader.cache_key==READER
    values = reader.read(texts,jobs=14,chunk=400)
    info = dict(panel=sha(json.dumps(ds).encode()),reader=READER,distinct=len(set(texts)),
                unreadable=values.count(None),readings=sha(json.dumps(values).encode()))
    (HERE/'soda.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)
