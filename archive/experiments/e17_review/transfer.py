"""Compare the same conversations across training volumes, resampling whole sessions."""
import csv,json,sys
from collections import defaultdict
import numpy as np
from ab import arms,key
from blind import examples,root,write,prev
def get(wave):
    report=root/f'wave-{wave}'
    with (report/'blind.csv').open() as f:labels={r['key']:r['label'] for r in csv.DictReader(f)}
    values=defaultdict(dict)
    for prompt,answers in examples(wave,arms).items():
        for arm,z in answers.items():values[arm][prompt]=int(labels[key(z)]!='odd')
    return values
def delta(a,b):
    assert a.keys()==b.keys()
    grouped=defaultdict(list)
    for k,v in a.items():grouped[k[:2]].append(b[k]-v)
    d,n=np.array([(sum(g),len(g)) for g in grouped.values()]).T
    draws=np.random.default_rng(125).integers(len(n),size=(10000,len(n)))
    vals=100*d[draws].sum(1)/n[draws].sum(1)
    return dict(before=sum(a.values()),after=sum(b.values()),turns=len(a),gain_pp=round(float(100*d.sum()/n.sum()),2),
                bootstrap_95_pp=np.round(np.quantile(vals,[.025,.975]),2).tolist())
def compare(first,last):
    a,b=get(first),get(last)
    vol=json.loads((prev/'volume.json').read_text())
    report=dict(earlier=vol[str(first)]['wires'],later=vol[str(last)]['wires'],
                deltas={k:delta(a[k],b[k]) for k in arms})
    write(root/f'wave-{last}/vs-{first}.json',report)
    print(report['deltas']['greedy'],report['deltas']['selector'])
if __name__=='__main__':compare(*map(int,sys.argv[1:]))
