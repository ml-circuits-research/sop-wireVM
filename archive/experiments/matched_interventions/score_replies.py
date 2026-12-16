"""Reconstruct both public trajectories and oracle opportunity from the paired ledger."""
import argparse
from collections import defaultdict
from itertools import groupby
import json

import numpy as np

from replay_replies import ARMS, COLUMNS, DESIGN, FROZEN, HERE, STORE, SPLITS, digest, trace, q
from score_actions import HEADER, action_type, rows_from, publish
from measure import paired

DEST = HERE/'reply-results.json'


def generate(split,meta,parents):
    saved = q.load(STORE/(split+'-reply-choices.json'))
    assert digest(saved)==meta['choices']
    for block,original in zip(saved,parents,strict=True):
        first = original[0]
        for i,r in enumerate(block):
            yield first['dialogue'],2*i,first['depth'],first['new'],*r


def assess(split,rows,parents,meta):
    paths = []
    samples = defaultdict(list)
    def add(k,x):
        samples[k].append(list(map(int,x)))
    if split!='soda':
        assert digest([block[0]['dialogue'] for block in parents])==meta['order']
    for (uid,records),old in zip(groupby(rows,key=lambda r:r['dialogue']),parents,strict=True):
        path = list(records)
        depth = old[0]['depth']
        assert uid==old[0]['dialogue'] and len(path)>=len(old)
        assert len(path)<=max(1,depth)
        data = []
        for j,row in enumerate(path):
            assert row['turn']==2*j and row['depth']==depth and row['unseen']==old[0]['new']
            encoded = [row[k] for k in COLUMNS[4:]]
            if j<len(old):
                ref = old[j]
                y = ref['memory']
                assert encoded[:3]==[ref['target'],y,action_type(ref,y)]
            else:
                assert encoded[:3]==[-1]*3
            if not j:
                assert all(encoded[t:t+3]==encoded[:3] for t in range(3,len(encoded),3))
            data.append(encoded)
        paths.append(data)
        active = np.ones(len(ARMS),bool)
        attainable = active.copy()
        errors = np.zeros(len(ARMS),int)
        opened = active.copy()
        for j,r in enumerate(data):
            y,k,kind = np.asarray(r).reshape(-1,3).T
            assert np.array_equal(attainable, y>=0)
            assert np.array_equal(attainable, (k>=0)&(kind>=0))
            attainable &= y>0
            correct = (k==y)&(y>0)
            errors[active & ~correct] = kind[active & ~correct]
            active &= correct
            if j==0:
                opened = kind!=0
            if j+1==depth:
                assert np.all(kind[correct]%4==3)
            else:
                assert np.all(np.isin(kind[correct]%4,(1,2)))
        assert not attainable.any() or len(path)==depth
        add('opening_contact',opened)
        if split=='soda':
            continue
        add('all',active)
        add('available',attainable)
        add('wrong_call',errors%4==3)
        add('wrong_transaction',errors==7)
        add('other_question',np.isin(errors%4,(1,2)))
        add('stopped',(errors==0)&~active)
        if depth==1:
            add('direct',active)
        if depth>=2:
            add('one_or_more',active)
            add('offered_one_or_more',attainable)
            if old[0]['new']:
                add('unseen_with_intervention',active)
        if depth>=3:
            add('two_or_more',active)
            add('offered_two_or_more',attainable)
    assert digest(paths)==meta['choices'] and len(paths)==meta['dialogues']
    actual = trace(paths)
    assert digest(actual)==meta['live'] and sum(map(len,actual))==meta['decisions']
    book = {}
    before = q.load(HERE/'results.json')[split]
    for k,x in samples.items():
        m = np.asarray(x)
        totals = m.sum(0).tolist()
        if k in before:
            assert totals[0]==before[k]['totals'][1] and len(m)==before[k]['n']
        if k.startswith('offered_') or k=='available':
            prev = k.removeprefix('offered_') if k!='available' else 'all'
            assert totals[0]==before['attainable'][prev]
        book[k] = dict(n=len(m),totals=totals,
                       addressed_vs_blind=paired(m[:,2]-m[:,1]),
                       addressed_vs_prior=paired(m[:,2]-m[:,0]),
                       addressed_vs_removed=paired(m[:,2]-m[:,3]))
    if split!='soda':
        for j in range(len(ARMS)):
            assert sum(book[k]['totals'][j] for k in ('all','wrong_call','other_question','stopped'))==len(paths)
        assert len(set(book['direct']['totals']))==1
    return book


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    check=parser.parse_args().verify
    frozen = q.load(FROZEN)
    assert frozen['design']==DESIGN and frozen['arms']==list(ARMS)
    assert frozen['fit']==q.sha((HERE/'reply-fit.json').read_bytes())
    assert frozen['selector']==q.sha((HERE/'fit.json').read_bytes())
    report = dict(arms=list(ARMS),design=DESIGN,sealed=q.sha(FROZEN.read_bytes()))
    for split in SPLITS:
        tag = 'reply-binding-'+split
        ref = q.load(HERE/'results.json')[split]
        old = rows_from('matched-interventions-'+split,ref['manifest'],HEADER)
        parents = [list(g) for _,g in groupby(old,key=lambda r:r['dialogue'])]
        if check:
            manifest = q.load(DEST)[split]['manifest']
        else:
            data = list(generate(split,frozen[split],parents))
            assess(split,[dict(zip(COLUMNS,row,strict=True)) for row in data],parents,frozen[split])
            manifest = publish('toolVSS/'+tag+'-v1',COLUMNS,data)
        stats = assess(split,rows_from(tag,manifest,COLUMNS),parents,frozen[split])
        report[split] = dict(stats,manifest=manifest)
        print(split,{k:v['totals'] for k,v in stats.items()},flush=True)
    if check:
        assert q.load(DEST)==report
    else:
        DEST.write_text(json.dumps(report,indent=2)+'\n')
