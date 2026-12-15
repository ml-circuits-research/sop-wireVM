"""Compact training labels point to existing SODA sentences. Never duplicate their circuits."""
import sys,os,gzip,csv,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from event_data import STORE,HERE,LABEL,SIGN,parse,multiline,HEADER
from wirevm.tools import grounded_reaction as tool
from experiments.e37_planning.export import publish


def batch(i):
    values = []
    offsets = [0]
    labels,eligible,multiple = [],[],[]
    with gzip.open(STORE/f'signals-{i:04}.csv.gz','rt') as f:
        for m,uid,j,k,n,lab,intro,e,syntax in csv.reader(f):
            ws = parse(multiline(syntax))
            ids = tool.features(ws,int(k),int(n))
            values.extend(ids)
            offsets.append(len(values))
            labels.append(SIGN.index(lab))
            eligible.append(bool(tool.anchor(ws)))
            multiple.append(int(n)>1)
    np.savez(STORE/f'matrix-{i:04}.npz',ids=np.array(values,np.int32),bounds=np.array(offsets,np.int64),
             labels=np.array(labels,np.int64),eligible=np.array(eligible,bool),multiple=np.array(multiple,bool))
    return i,len(labels),sum(eligible)


def manifest(tag,a,b):
    stats = Counter()
    sources = Counter()
    first = {}
    records = []
    for i in range(a,b):
        stats.update(json.loads((STORE/f'signals-{i:04}.json').read_text()))
        with gzip.open(STORE/f'signals-{i:04}.csv.gz','rt') as f:
            for r in csv.reader(f):
                if r[6]:
                    sources[r[6]]+=1
                    first.setdefault(r[6],r[:4]+[r[7]])
                if tag=='train' or r[6]:
                    records.append(r[:-1])
    domain = 'toolVSS/reaction-links-'+tag+'-v1'
    out = dict(counts=stats,domain=domain,n=len(records),sha=publish(domain,HEADER[:-1],records))
    if tag=='train':
        with (STORE/'prefix-0-100.csv').open() as f:
            observed = {s:(int(shared),int(n)) for s,shared,n in csv.reader(f) if s in LABEL}
        assert all(observed[s][0]>=150 and sources[s]>0 for s in LABEL)
        with (HERE/'evidence.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('family prefix shared total linked module uid turn slot response_sentence'.split())
            for text,family in LABEL.items():
                w.writerow([family,text,*observed[text],sources[text],*first[text]])
    (HERE/(tag+'.json')).write_text(json.dumps(out,indent=2)+'\n')
    print(out,flush=True)


if __name__=='__main__':
    for label in sys.argv[1:]:
        a,b = {'train':(0,100),'calibration':(100,120),'test':(120,145)}[label]
        with ProcessPoolExecutor(12) as pool:
            for i,n,e in pool.map(batch,range(a,b)):
                print(i,n,e,flush=True)
        manifest(label,a,b)
