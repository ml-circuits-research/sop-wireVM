"""Archive the two conditional targets and admissible choices without any raw values."""
import argparse
from collections import Counter
import json

import numpy as np

from fold_arguments import HERE, STORE, DESIGN, q
from fit import OBS
from score_changes import rows_from, publish

NAME='alternative-paths-train'
HEADER=('dialogue','turn','method','arguments','revised_mask','alternative_mask')
COLUMNS=('dialogue','turn','options','complete_mask','target')


def parent():
    source=HERE.parent
    full=q.load(source/'joint_transition/targets.json')['manifest']
    changed=q.load(source/'observed_history/targets.json')['manifest']
    rows=rows_from('joint-transition-train',full,COLUMNS)
    patch={(r['dialogue'],r['turn']):r for r in rows_from('observed-history-train',changed,COLUMNS)}
    for i,r in enumerate(rows):
        rows[i]=patch.pop((r['dialogue'],r['turn']),r)
    assert not patch
    return rows,(full,changed)


def encode(meta,old):
    path=STORE/'train.npz'
    assert q.sha(path.read_bytes())==meta['sha256']
    assert q.sha((OBS/'train.npz').read_bytes())==meta['parent']
    with np.load(path,allow_pickle=False) as data, np.load(OBS/'train.npz',allow_pickle=False) as m:
        y,evidence,offsets=data['goals'],data['features'],m['steps']
    def mask(column):
        return sum(int(ok)<<i for i,ok in enumerate(column))
    for row,(method,args),lo,hi in zip(old,y,offsets[:-1],offsets[1:],strict=True):
        assert hi-lo==row['options']
        yield (row['dialogue'],row['turn'],int(method),int(args),
               mask(evidence[lo:hi,0]),mask(evidence[lo:hi,1]))


def validate(meta,old,data):
    assert meta['protocol']==DESIGN
    tally=Counter()
    for r,s in zip(old,data,strict=True):
        assert (r['dialogue'],r['turn'])==(s['dialogue'],s['turn'])
        n,m,v,a,b=(r['options'],s['method'],s['arguments'],s['revised_mask'],s['alternative_mask'])
        assert 0<=v<=2 and 0<=m<n+2 and (m==0)==(r['target']==0)
        assert 0<=a<1<<n and 0<=b<1<<n
        assert b & ~r['complete_mask']==0 and r['complete_mask'] & ~(a|b)==0
        if m<2:
            assert not v and r['target']<2
            tally['wait' if m==0 else 'absent_method']+=1
            continue
        bit=1<<(m-2)
        if v:
            assert (a if v==1 else b)&bit
        if r['target']>=2:
            assert m==r['target'] and v==(2 if b&bit else 1)
        else:
            assert v!=2 and (v!=1 or not (r['complete_mask']&bit) or b&bit)
        tally[v]+=1
    assert len(data)==meta['positions']
    assert [tally[i] for i in range(3)]==meta['arguments']
    assert all(tally[k]==meta[k] for k in ('wait','absent_method'))
    return dict(positions=len(data),calls=len(data)-tally['wait'],method_missing=tally['absent_method'],
                neither=tally[0],revised=tally[1],original_only=tally[2])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    path=HERE/'targets.json'
    meta=q.load(HERE/'training.json')
    rows,inputs=parent()
    if args.verify:
        digest=q.load(path)['manifest']
    else:
        values=list(encode(meta,rows))
        validate(meta,rows,[dict(zip(HEADER,row,strict=True)) for row in values])
        digest=publish('toolVSS/'+NAME+'-v1',HEADER,values)
    check=validate(meta,rows,rows_from(NAME,digest,HEADER))
    out=dict(inputs=list(inputs),manifest=digest,**check)
    if args.verify:
        assert q.load(path)==out
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')
    print(out)
