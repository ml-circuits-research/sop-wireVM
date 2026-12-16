"""Count demonstrations per operator and per source. No prediction files are read."""
from shared import *
from wirevm.tools.editor_policy import OPS

if __name__=='__main__':
    counts=Counter()
    sources=Counter()
    split=['train','dev','test']
    for group in episodes(split):
        for row in group:
            ops=[w.type for w in parse(row['calls'])]
            for k in ops:
                counts[k,row['split']]+=1
            for k in set(ops):
                sources[k,row['split']]+=1
    with (SPEC.parent/'operator-coverage.csv').open('w') as stream:
        out=csv.writer(stream,lineterminator='\n')
        out.writerow(['tool',*[s+'_'+unit for unit in ('requests','calls') for s in split]])
        for k in OPS[1:]:
            out.writerow([k,*[bank[k,s] for bank in (sources,counts) for s in split]])
    assert sum(counts.values())==specification()['replayed']['calls']
    print('train dev test',*[sum(counts[k,s] for k in OPS[1:]) for s in split])
    print('tools absent from test',*[k for k in OPS[1:] if not counts[k,'test']])
