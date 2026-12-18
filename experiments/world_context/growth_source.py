"""Join train-only history prefixes to the exact short presentations of steps."""
from collections import defaultdict, Counter
import csv
import gzip
import json
from hashlib import sha256
from pathlib import Path
import numpy as np
from metrics import ROOT, read, sha
from retention import restore_mix
from steps import schedule
from train import DEST, source

folder=ROOT/'growth'
public=Path('../sop-llm-dataset/dataset/assistant/editor-context-v1')


def identity(r):
    return tuple(r[k] for k in ('text','syntax','calls'))


def available():
    meta=read(public/'edition.json')
    assert meta['donors']==sha(ROOT/'donors.jsonl')
    assert meta['inputs']['prefixes.csv.gz']==sha(public/'prefixes.csv.gz')
    assert sha(DEST/'typed/wire.npz')==meta['base']
    spec=read(ROOT/'runs/wireVSS/steps/5/training.json')['spec']['data']
    with np.load(ROOT/'steps/pilot.npz',allow_pickle=False) as d:
        selected,used=d['selection'],d['ids']
    for k,a in [('selection',selected),('ids',used)]:
        assert sha256(a.tobytes()).hexdigest()==spec['history'][k]
    with np.load(DEST/'typed/wire.npz',allow_pickle=False) as d:
        dev,module=d['dev'],d['module']
    indices=np.flatnonzero((module==0)&~dev)
    short=selected[~np.isin(selected,used)]
    remap,_=restore_mix(module,dev,short,89893,source('typed')[0]['modules'])
    slots=short[remap[short]==short]
    setup=schedule(slots,1068,len(dev))
    for a,k in [(remap,'mapping'),(setup,'setup_mapping')]:
        assert sha256(a.astype('<i4').tobytes()).hexdigest()==spec[k]
    return indices,set(slots[setup[slots]<0])


def build():
    indices,allowed=available()
    pool=list(map(json.loads,(ROOT/'donors.jsonl').read_bytes().splitlines()))
    by_key={(r['source'],r['session'],r['turn']):r for r in pool}
    assert len(by_key)==len(pool) and all(r['split']=='train' for r in pool)
    seq=defaultdict(list)
    options=defaultdict(list)
    with gzip.open(public/'prefixes.csv.gz','rt') as f:
        for h,t,src,sid,turn,digest in list(csv.reader(f))[1:]:
            h,t=int(h),int(t)
            r=by_key[src,sid,turn]
            assert len(seq[h])==t and turn=='0'
            seq[h].append([src,sid,digest])
            if t>0:
                options[identity(r)].append((h,t))
    for positions in options.values():
        positions.sort(key=lambda p:sha256(f'growth-v1/{p[0]}/{p[1]}'.encode()).digest())
    mapped=defaultdict(dict)
    offset=0
    with gzip.open(ROOT/'train.jsonl.gz','rb') as f, gzip.open(public/'assignments.csv.gz','rt') as table:
        for raw,record in zip(f,csv.DictReader(table),strict=True):
            n=int(record['supervised'])
            if n and indices[offset] in allowed and record['source'].startswith('talk-'):
                seq0=json.loads(raw)
                r=seq0[0]
                assert r['split']=='train' and r['turn']=='0' and r['session']==record['session']
                assert n==sum(x['example']!='context' for x in seq0)
                choices=options[identity(r)]
                if r['example']!='context' and choices:
                    h,t=choices.pop()
                    assert t not in mapped[h]
                    mapped[h][t]=[int(indices[offset]),r]
            offset+=n
    assert offset==len(indices)==864502 and len(seq)==2048
    folder.mkdir(exist_ok=False)
    (folder/'join.json').write_text(json.dumps(dict(seq=seq,mapped=mapped,
        donors=sha(ROOT/'donors.jsonl'),source=sha(public/'edition.json'))))
    print(sum(map(len,mapped.values())),len(mapped),len(allowed))


if __name__=='__main__':
    build()
