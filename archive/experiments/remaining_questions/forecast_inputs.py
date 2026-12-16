"""Derive supervision from simulator actions separately from public frame construction."""
import argparse
import json
from multiprocessing import get_context
from pathlib import Path
import os

import numpy as np
import torch

import collect_actions as c
from score_actions import q, rows_from, publish
from wirevm.tools.intervention import Kind
from wirevm.tools.remaining_questions import frame

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['GDATA'])
PLAN = q.sha((HERE/'protocol.md').read_bytes())
TRAIN = HERE/'training.json'
TAG = 'remaining-questions-train'
KEYS = ('dialogue','turn','fold','actions','next_action','methods','destination','fields',
        'now','later','absent_now','absent_later')


def requests(steps):
    return {(a.service,k) for step in steps if step.kind==Kind.REQUEST and (a:=step.action)
            for k in a.fields}


def encode(keys,values):
    return sum(1<<i for i,k in enumerate(keys) if k in values)


def supervision(position,steps,method):
    """Private targets. Count even missing fields when assessing exact agreement."""
    now, later = requests(steps[:1]), requests(steps)
    target = 1+position.methods.index(method) if method in position.methods else 0
    keys = position.fields
    return (target,encode(keys,now),encode(keys,later),len(now-set(keys)),len(later-set(keys)))


def training(uid):
    side = c.p.side(uid)
    view = c.views[side]
    turns,steps = c.p.ds[uid],c.records[uid]
    method = turns[2*len(steps)-1][1][0]
    messages,own,rows = [],[],[]
    for j,step in enumerate(steps):
        text = turns[2*j][0]
        messages.append((text,c.p.syntax[text]))
        opts = view.project(messages)
        menu = view.menu(messages,own,opts)
        pos = frame(opts,menu,own)
        expected = c.match(menu.choices,step)
        target,*values = supervision(pos,steps[j:],method)
        row = (uid,2*j,side,len(menu.choices),expected,len(pos.methods),target,len(pos.fields),*values)
        rows.append((row,pos.method_features,pos.singles,np.packbits(pos.compatible,axis=1),
                     np.packbits(pos.requested,axis=1),q.sha(menu.features.tobytes())))
        if not expected:
            break
        own.append(menu.choices[expected])
    return rows


def check(data):
    stats = dict(positions=len(data),dialogues=sum(r['turn']==0 for r in data),
                 outside=sum(r['destination']==0 for r in data),
                 next_fields=sum(r['now'].bit_count()+r['absent_now'] for r in data),
                 remaining_fields=sum(r['later'].bit_count()+r['absent_later'] for r in data),
                 change=sum(r['now']!=r['later'] for r in data))
    for r in data:
        assert 0<=r['destination']<=r['methods'] and r['now']&r['later']==r['now']
        assert r['later']<1<<r['fields'] and r['absent_now']<=r['absent_later']
        assert r['fold']==c.p.side(r['dialogue'])
    before=q.load(c.HERE/'train.json')
    assert (stats['positions'],stats['dialogues'])==(before['turns'],before['dialogues'])
    return stats


def collect():
    c.init('train')
    baseline,groups,_ = c.load('train')
    expected = iter([(uid,2*i,r[0],r[1]) for uid,_,_,series in groups for i,r in enumerate(series)])
    data,methods,singles,edges,nodes = [],[],[],[],[]
    start = 0
    with get_context('fork').Pool(14) as pool:
        for n,seq in enumerate(pool.imap(training,c.p.ds,chunksize=8),1):
            for row,m,ix,e,t,checksum in seq:
                uid,turn,_,count,action = row[:5]
                assert (uid,turn,count,action)==next(expected)
                assert q.sha(baseline[start:start+count].tobytes())==checksum
                methods.append(m)
                singles.append(ix+start)
                edges.append(e)
                nodes.append(t)
                data.append(row)
                start += count
            if n%3000==0:
                print(n,len(data),flush=True)
    assert start==len(baseline) and next(expected,None) is None
    assert all(x[5]==3 for x in data)
    w = max(a.shape[1] for a in nodes)
    output = STORE/'graph.npz'
    np.savez(output,method=np.stack(methods),single=np.concatenate(singles),
             edge=np.concatenate(edges),field=np.concatenate(
                 [np.pad(a,((0,0),(0,w-a.shape[1]))) for a in nodes]))
    stats = check([dict(zip(KEYS,r,strict=True)) for r in data])
    record = dict(stats,design=PLAN,parent=q.sha((c.HERE/'train.json').read_bytes()),
                  sha256=q.sha(output.read_bytes()),manifest=publish('toolVSS/'+TAG+'-v1',KEYS,data))
    TRAIN.write_text(json.dumps(record,indent=2)+'\n')
    print(record)


def rows():
    table = q.load(TRAIN)
    assert table['design']==PLAN and table['parent']==q.sha((c.HERE/'train.json').read_bytes())
    data = rows_from(TAG,table['manifest'],KEYS)
    assert all(table[k]==v for k,v in check(data).items())
    return data


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    torch.set_num_threads(1)
    if not parser.parse_args().verify:
        collect()
    print(check(rows()))
