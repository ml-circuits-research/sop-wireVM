"""Recover the exact targets independently of the menu builder, then verify the marginal masks."""
import argparse
from itertools import groupby
import json
import numpy as np
from prepare_replies import HERE,STORE,openings,q
from score_changes import publish,rows_from

NAME='earned-replies-train'
HEAD=('dialogue','turn','social','choices','target','first','second','third')


def positions():
    digest=q.load(HERE.parent/'matched_interventions/results.json')['train']['manifest']
    records=rows_from('matched-interventions-train',digest,('dialogue','turn','size','encoded','target'))
    for uid,seq in groupby(records,key=lambda r:r['dialogue']):
        for r in seq:
            ask=[i for i in range(r['size']) if (r['encoded']>>(3*i))&7==1]
            y=ask.index(r['target'])+1 if r['target'] in ask else 0
            yield uid,r['turn'],0,len(ask)+1,y
            if not y:
                break
    for uid in openings():
        yield uid,0,1,None,0


def create(items):
    archive=STORE/'inputs.npz'
    assert q.sha(archive.read_bytes())==q.load(HERE/'training.json')['hash']
    with np.load(archive,allow_pickle=False) as z:
        lengths,y,links=z['lengths'],z['targets'],z['belongs']
    start=0
    rows=[]
    for (uid,j,social,width,label),n,actual in zip(items,lengths,y,strict=True):
        assert label==actual and (social or n==width)
        sets=[sum(1<<int(i) for i in np.flatnonzero(v)) for v in links[start:start+n].T]
        rows.append((uid,j,social,int(n),label,*sets))
        start+=n
    assert start==len(links)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--verify',action='store_true')
    verify=p.parse_args().verify
    path=HERE/'targets.json'
    items=list(positions())
    meta=q.load(HERE/'training.json')
    assert q.sha(json.dumps([(uid,j//2) for uid,j,*_ in items]).encode())==meta['ids']
    if verify:
        digest=q.load(path)['manifest']
    else:
        new=create(items)
        digest=publish('toolVSS/'+NAME+'-v1',HEAD,new)
    rows=rows_from(NAME,digest,HEAD)
    assertions=0
    for r,(uid,j,social,width,label) in zip(rows,items,strict=True):
        assert (r['dialogue'],r['turn'],r['social'],r['target'])==(uid,j,social,label)
        assert (social or width==r['choices']) and 0<=label<r['choices']
        masks=[r[k] for k in HEAD[5:]]
        assert bool(masks[0])==bool(label)
        for mask in masks:
            assert not mask&1 and mask.bit_length()<=r['choices']
            if mask:
                assert mask&(1<<label)
                assertions+=1
    assert sum(v['choices'] for v in rows)==meta['options']
    report=dict(manifest=digest,positions=len(rows),fields=assertions)
    if verify:
        assert report==q.load(path)
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
    print(report)
