"""Exact observed intervention chains and first operations. Compare by whole dialogues."""
import argparse
from collections import Counter,defaultdict
from itertools import groupby
import json

import numpy as np
from hidden import publish,rows_from
from measure import paired
from freeze_actions import HERE,STORE,PLAN,SPLITS,ARMS,q,load,sealed

BASE = ('dialogue','turn','depth','new','size','target','kind','examples','formed','encoded')
HEADER = BASE+ARMS


def records(split):
    _,groups,_ = load(split)
    predictions = iter(sealed(split)) if split!='train' else None
    for uid,depth,novel,steps in groups:
        for j,(n,y,k,hints,formed,kinds) in enumerate(steps):
            encoded = sum(v<<(3*i) for i,v in enumerate(kinds))
            yield (uid,2*j,depth,novel,n,y,k,hints,formed,encoded,
                   *(next(predictions) if predictions else []))
    if predictions:
        assert next(predictions,None) is None


def action_type(r,i):
    assert 0<=i<r['size']
    return (r['encoded']>>(3*int(i)))&7


def score(split,rows):
    population = defaultdict(list)
    paths = []
    counts = Counter()
    support = Counter()
    live_positions = 0
    for uid,it in groupby(rows,key=lambda r:r['dialogue']):
        group = list(it)
        depth = group[0]['depth']
        if split!='soda':
            assert 1<=len(group)<=depth
        for j,r in enumerate(group):
            assert r['turn']==2*j and r['depth']==depth
            assert action_type(r,0)==0 and r['encoded']<1<<(3*r['size'])
            if r['target']:
                assert r['formed'] and not r['examples'] and action_type(r,r['target'])%4==r['kind']
            else:
                assert j+1==len(group)
        possible = int(bool(group[-1]['target']))
        if possible:
            assert depth==len(group) and group[-1]['kind']==3
        support['all']+=possible
        support['one_or_more']+=possible*int(depth>=2)
        support['two_or_more']+=possible*int(depth>=3)
        counts['dialogues']+=1
        counts['turns']+=len(group)
        counts['targets']+=sum(bool(r['target']) for r in group)
        if split=='train':
            continue
        live = np.ones(len(ARMS),bool)
        earned = np.zeros(len(ARMS),int)
        mismatch = np.zeros(len(ARMS),int)
        matched = np.zeros(len(ARMS),bool)
        trace = []
        confirmed = np.zeros(len(ARMS),bool)
        tx = np.zeros(len(ARMS),bool)
        for j,r in enumerate(group):
            if not live.any():
                break
            pred = np.array([r[a] for a in ARMS])
            types = np.array([action_type(r,x) for x in pred])
            if not j:
                assert pred[1]==pred[2]
                population['opening_contact'].append(pred!=0)
                population['opening_operation'].append(types%4==3)
                population['opening_question'].append((types%4==1)|(types%4==2))
            trace.append([r['target'],*np.where(live,pred,-1).tolist()])
            hit = live&(pred>0)&(pred==r['target'])
            miss = live&~hit
            mismatch[miss] = types[miss]
            if r['kind']==3:
                matched |= hit
                tx |= hit & (types==7)
            elif r['kind']==2:
                confirmed |= hit
                earned += hit
            else:
                earned += hit
            live = hit
        paths.append(trace)
        live_positions+=len(trace)
        if split=='soda':
            continue
        assert not (tx & ~confirmed).any()
        population['all'].append(matched)
        population['confirmed_draft'].append(confirmed)
        population['matched_transaction'].append(tx)
        if depth>=2:
            population['one_or_more'].append(matched)
            population['earned'].append(earned>0)
        if depth>=3:
            population['two_or_more'].append(matched)
            population['earned_first_on_long'].append(earned>=1)
            population['earned_twice'].append(earned>=2)
        if group[0]['new']:
            population['unseen'].append(matched)
        if depth==1:
            population['direct'].append(matched)
        population['wrong_call'].append(mismatch%4==3)
        population['wrong_transaction'].append(mismatch==7)
        population['other_question'].append((mismatch%4==1)|(mismatch%4==2))
        population['stopped'].append((mismatch==0)&~matched)
    meta = q.load(HERE/(split+'.json'))
    assert counts['dialogues']==meta['dialogues'] and counts['turns']==meta['turns']
    for k,ref in zip(('all','one_or_more','two_or_more'),('possible','intervention','multiple'),strict=True):
        assert support[k]==meta['counts'].get(ref,0)
    result = dict(counts=counts,attainable=support)
    if split!='train':
        live = q.load(HERE/'sequential.json')
        assert live['frozen']==q.sha((HERE/'frozen.json').read_bytes())
        raw = json.dumps(paths,separators=(',',':')).encode()
        assert q.sha(raw)==live[split]['sha256'] and live_positions==live[split]['positions']
    for k,stats in population.items():
        x = np.stack(stats).astype(int)
        result[k] = dict(n=len(x),totals=x.sum(0).tolist(),
                         memory_vs_without=paired(x[:,1]-x[:,0]),memory_vs_removed=paired(x[:,1]-x[:,2]))
    if split in ('dev','test'):
        assert all(sum(result[k]['totals'][i] for k in ('all','wrong_call','other_question','stopped'))
                   ==counts['dialogues'] for i in range(len(ARMS)))
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args()
    path = HERE/'results.json'
    obj = dict(design=PLAN,arms=list(ARMS),sequential=q.sha((HERE/'sequential.json').read_bytes()))
    for split in ('train',*SPLITS):
        tag = 'matched-interventions-'+split
        header = BASE if split=='train' else HEADER
        if args.verify:
            digest = q.load(path)[split]['manifest']
            data = rows_from(tag,digest,header)
        else:
            raw = list(records(split))
            data = [dict(zip(header,r,strict=True)) for r in raw]
            digest = None
        stats = score(split,data)
        if not args.preview and not args.verify:
            digest = publish('toolVSS/'+tag+'-v1',header,raw)
            assert data==rows_from(tag,digest,header)
        obj[split]=dict(stats,manifest=digest)
        print(split,{k:v.get('totals',v) for k,v in stats.items()},flush=True)
    if args.verify:
        assert q.load(path)==obj
    elif not args.preview:
        path.write_text(json.dumps(obj,indent=2)+'\n')
