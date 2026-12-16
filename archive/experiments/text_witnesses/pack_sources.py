"""Index source offsets once per dialogue. Only the training pass exposes its next operation."""
import json
import os
from pathlib import Path
from collections import Counter
import numpy as np

from prefixes import source, read, timeline, sha
from wirevm.tools import text_witnesses as w

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['F'])
PLAN = sha((HERE/'protocol.md').read_bytes())


def load(path):
    return json.loads(path.read_text())


def prefixes(turns, syntax):
    memory = w.Memory()
    for i,(before,_),user,_ in timeline(turns):
        if i:
            memory.add(i-1,before,syntax[before],1)
        memory.add(i,user,syntax[user],0)
        yield i,memory


def training():
    schema,ds = source('train')
    syntax,meta = read(ds)
    assert all(load(HERE/'train.json')[k]==v for k,v in meta.items())
    methods,queries = w.coordinates(schema)
    tokens, index, labels = [], [], []
    seen = Counter()
    start = 0
    for name,turns in ds:
        for i,mem in prefixes(turns,syntax):
            call = turns[i+1][1]
            if not call:
                continue
            seen['operations'] += 1
            for k,qid in methods[call[0]].items():
                value = call[1].get(k)
                label = mem.matches(value) if value else []
                seen['queries'] += 1
                seen['provided'] += value is not None
                seen['copyable'] += bool(label)
                seen['repeated'] += len(label)>1
                labels.append(label)
                index.append([start,mem.length,qid,i+1])
        tokens.append(mem.matrix())
        start += mem.length
    pairs = np.full((len(labels),max(map(len,labels)),2),-1,dtype=np.int32)
    for i,row in enumerate(labels):
        if row:
            pairs[i,:len(row)] = row
    dst = OUT/'pack.npz'
    np.savez_compressed(dst,tokens=np.vstack(tokens),index=np.array(index,np.int32),queries=queries,labels=pairs)
    record = dict(observed=seen, tokens=start, max_length=max(r[1] for r in index), sha256=sha(dst.read_bytes()),
                  protocol=PLAN,inputs=meta['digest'])
    print(record)
    (HERE/'pack.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    training()
