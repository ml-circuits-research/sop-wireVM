"""Swap the preceding intervention bidirectionally. All other public observations stay fixed."""
import argparse
from collections import defaultdict
from itertools import groupby
import json
from multiprocessing import get_context

import numpy as np
import torch

import collect_actions as c
from score_actions import HEADER,rows_from,publish
from freeze_actions import HERE,PLAN,SPLITS,q,models,choose

COLS = ('dialogue','pair','width','first','alternative','kind','target','original','exchanged')


def eligible(split):
    source = q.load(HERE/'results.json')[split]
    rows = rows_from('matched-interventions-'+split,source['manifest'],HEADER)
    return {uid:group[:2] for uid,stream in groupby(rows,key=lambda r:r['dialogue'])
            if (group:=list(stream))[0]['kind']==1 and group[0]['target']>0
            and group[0]['memory']==group[0]['target']}


def messages(uid,n):
    return [(x,c.p.syntax[x]) for x,_ in c.p.ds[uid][:2*n:2]]


def opening(uid):
    menu = c.position(uid,messages(uid,1),[])
    original = menu.choices[selected[uid][0]['memory']]
    alternatives = {a:i for i,a in enumerate(menu.choices) if a.kind==original.kind and
                    a.service==original.service and len(a.fields)==len(original.fields)}
    return uid,original,alternatives


def pairing(options):
    waiting = defaultdict(list)
    index = 0
    for uid,a,possible in options:
        group = waiting[a.service,len(a.fields)]
        for j,(other,b,available) in enumerate(group):
            if b!=a and b in possible and a in available:
                group.pop(j)
                yield uid,index,a,b,possible[b]
                yield other,index,b,a,available[a]
                index += 1
                break
        else:
            group.append((uid,a,possible))


def swapped(item):
    uid,index,original,other,alternative = item
    texts = messages(uid,2)
    left = c.position(uid,texts,[original])
    right = c.position(uid,texts,[other])
    assert left.choices==right.choices
    assert np.array_equal(left.masked().features,right.masked().features)
    a,b = choose(pair,left),choose(pair,right)
    assert (a[0],a[2])==(b[0],b[2])
    first,current = selected[uid]
    assert a[1]==current['memory'] and a[2]==current['removed']
    return uid,index,len(original.fields),first['target'],alternative,current['kind'],current['target'],a[1],b[1]


def delta(a,b,valid):
    pairs = len(a)
    size = valid.sum(1)
    if not size.sum():
        return dict(n=0)
    unit = ((a.astype(int)-b.astype(int))*valid).sum(1)
    rng = np.random.default_rng(731)
    ix = rng.integers(0,pairs,(10000,pairs))
    denom = size[ix].sum(1)
    draws = unit[ix].sum(1)[denom>0]/denom[denom>0]
    interval = [unit.sum()/size.sum(),*np.percentile(draws,[2.5,97.5])]
    return dict(n=int(size.sum()),original=int((a&valid).sum()),exchanged=int((b&valid).sum()),
                pp=np.round(np.array(interval)*100,4).tolist())


def stats(rows):
    ids = {r['dialogue'] for r in rows}
    assert len(ids)==len(rows) and len(rows)%2==0
    for i,r in enumerate(rows):
        assert r['pair']==i//2 and r['first']!=r['alternative']
        assert r['width']==rows[i^1]['width']
        first,second = selected[r['dialogue']]
        assert first['target']==r['first'] and second['target']==r['target']
        assert first['size']>r['alternative']>0 and 0<=r['exchanged']<second['size']
        assert second['memory']==r['original'] and second['kind']==r['kind']
    field = lambda k:np.array([r[k] for r in rows]).reshape(-1,2)
    x,y,z = field('original'),field('exchanged'),field('target')
    a,b = (x==z)&(x>0),(y==z)&(y>0)
    both = np.ones((len(a),1),bool)
    return dict(eligible=len(selected),pairs=len(a),decisions_changed=int((x!=y).sum()),
                next=delta(a,b,z>=0),both=delta(a.all(1,keepdims=True),b.all(1,keepdims=True),both),
                operation=delta(a,b,field('kind')==3),question=delta(a,b,field('kind')!=3))


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    path = HERE/'exchange.json'
    result = dict(design=q.sha((HERE/'exchange.md').read_bytes()),protocol=PLAN)
    torch.set_num_threads(1)
    if not check:
        pair = tuple(models())
    for split in SPLITS[:2]:
        tag = 'question-exchange-'+split
        selected = eligible(split)
        if check:
            digest=q.load(path)[split]['manifest']
        else:
            c.init(split)
            keys=sorted(selected,key=lambda uid:q.sha(('exchange:'+uid).encode()))
            with get_context('fork').Pool(14) as pool:
                options = pool.map(opening,keys,chunksize=6)
                raw = pool.map(swapped,list(pairing(options)),chunksize=4)
            stats([dict(zip(COLS,row,strict=True)) for row in raw])
            digest=publish('toolVSS/'+tag+'-v1',COLS,raw)
        result[split]=dict(stats(rows_from(tag,digest,COLS)),manifest=digest)
        print(split,result[split],flush=True)
    if check:
        assert result==q.load(path)
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
