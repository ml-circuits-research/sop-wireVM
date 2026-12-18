"""Measure the actual input to the first choice, before any result on this turn."""
import json
from pathlib import Path
import subprocess
import sys
import os
from hashlib import sha256
from types import SimpleNamespace
from functools import partial

import numpy as np

from bank import encode, require
from train import source, sha, DEST
from sampling import indices
from wire_fit import Data


def audit(d, menu, *, per_row=False):
    # Use the encoder's own role/value keys, never the learned hash buckets.
    js = """
    import {hasher} from './browser/editor-encoder.mjs'
    const key=hasher(2)
    const types=['dialog.claim','dialog.entity','dialog.topic','dialog.mention',
                 'dialog.question','dialog.clarify','draw.node','draw.focus','draw.edge','frames.role']
    console.log(JSON.stringify({
      known:key(JSON.stringify(['dialog.finding','status','str',0]),'known').slice(0,2),
      turn:Array.from({length:257},(_,i)=>key(JSON.stringify(['dialog.finding','turn','atom',0]),String(i*2)).slice(0,2)),
      types:Object.fromEntries(types.map(t=>[t,key('type',t).slice(0,2)])),
      index:Array.from({length:257},(_,i)=>key(JSON.stringify(['channel.turn','index','atom',0]),String(i*2)).slice(0,2))
    }))
    """
    keys=json.loads(subprocess.check_output(['node','--input-type=module','-e',js]))
    wires=d['wire']
    lengths=d['lens']
    starts=lengths.cumsum()-lengths
    kinds=d['types']
    first=d['sizes'].cumsum()-d['sizes']
    features=d['features']
    pos=np.flatnonzero(kinds[wires]==menu['classes'].index('channel.turn'))
    # Later calls can emit assistant channel.turn wires. Use only the first.
    head=pos[np.searchsorted(pos,starts)]
    state=head-starts
    require(np.all((state>0)&(state<lengths)),'Missing request boundary')
    choose=first[wires]
    decision=np.flatnonzero(d['sizes'][wires]==1)
    initial=decision[np.searchsorted(decision,starts)]-starts
    require(np.all((state<initial)&(initial<lengths)),'Missing first decision')
    name,value=zip(*keys['index'])
    require(len(set(value))==len(value),'Clock hash collision')
    # Slot order comes from perception() in browser/editor-wires.mjs.
    clock=features[choose[head]+7,:2]
    idx=np.full(len(state),-1)
    require(np.all(clock[:,0]==name[0]),'Wrong clock slot')
    for i,k in enumerate(value):
        idx[clock[:,1]==k]=i
    require(np.all(idx>=0),'Unknown clock value')
    # Lower bound on actual use. Follow the exact argument of each report to
    # a known finding, then compare its source turn to the current clock.
    report=menu['ops'].index('tool.dialog-report')
    require(menu['slots'][report]==['finding'],'Report contract changed')
    calls=d['gold'][d['gold'][:,2]==report]
    rows=calls[:,0]
    targets=calls[:,3]-len(menu['public'])
    require(np.all((targets>initial[rows])&(targets<calls[:,1])),'Report reached beyond its prefix')
    finding=wires[starts[rows]+targets]
    require(np.all(kinds[finding]==menu['classes'].index('dialog.finding')),'Missing result')
    known=np.all(features[first[finding]+7,:2]==keys['known'],axis=1)
    turns=features[first[finding[known]]+d['sizes'][finding[known]]-2,:2]
    turn_index={tuple(pair):i for i,pair in enumerate(keys['turn'])}
    lag=idx[rows[known]]-np.array([turn_index[tuple(pair)] for pair in turns],dtype=int)
    require(np.all(lag>=0),'Reference to a future turn')
    age=np.zeros(len(state),dtype=int)
    np.maximum.at(age,rows[known],lag)
    # Truncate each example at its FIRST choose. Count typed claims and mentions
    # in the public board plus declared markers, before the model acts.
    tags=np.zeros(len(first),dtype=np.uint8)
    names=list(keys['types'])
    for i,t in enumerate(names):
        tags[np.all(features[first,:2]==keys['types'][t],axis=1)]=i+1
    # The two participant stubs have only a key. Other entities also have a parent and role.
    tags[(tags==names.index('dialog.entity')+1)&(d['sizes']==5)]=0
    ids=tags[wires]
    def count(t):
        cumulative=np.cumsum(ids==names.index(t)+1,dtype=np.int32)
        return cumulative[starts+initial-1]-cumulative[starts-1]*(starts!=0)
    claims=count('dialog.claim')
    entities=count('dialog.entity')
    nodes=count('draw.node')
    roles=count('frames.role')
    focus=count('draw.focus')
    pending=count('dialog.clarify')+count('dialog.question')
    mentions=count('dialog.mention')
    decisions=np.bincount(d['gold'][:,0])
    def calls_of(op):
        return np.bincount(d['gold'][d['gold'][:,2]==menu['ops'].index(op),0],minlength=len(state))
    writes=calls_of('tool.frame-set')
    reports=calls_of('tool.dialog-report')
    social=calls_of('tool.dialog-reply')
    visible=count('draw.node')>0
    large=(state+roles)>100
    deep=idx>=10
    first_ops=d['gold'][np.r_[True,np.diff(d['gold'][:,0])!=0]]
    require(np.array_equal(first_ops[:,0],np.arange(len(lengths))) and
            np.array_equal(first_ops[:,1],initial),'Expected complete first targets')
    draw=np.array([(s or '').startswith('tool.draw-') for s in menu['ops']])[first_ops[:,2]]
    if per_row:
        return dict(state=state+roles,clock=idx,gap=age,nodes=nodes,claims=claims,roles=roles,
                    first=head,starts=starts,until=starts+initial,role_tags=tags==names.index('frames.role')+1)
    train=np.flatnonzero(~d['dev']) if 'dev' in d else np.arange(len(state))
    def summary(mask):
        def n(condition):
            return int(np.count_nonzero(condition[mask]))
        def distribution(array):
            return dict(zip(('min','median','p90','p99','max'),np.quantile(array[mask],[0,.5,.9,.99,1],method='nearest').tolist()))
        def total(array):
            return int(array[mask].sum())
        return dict(rows=len(mask),above_100=n(large),after_ten_and_above_100=n(deep&large),
                    large_mixed_after_ten=n(deep&large&visible&(claims>0)),
                    multiple_frame_sets=n(writes>=2),multiple_reports=n(reports>=2),
                    set_and_report=n((writes>0)&(reports>0)),set_and_reply=n((writes>0)&(social>0)),
                    state_wire_occurrences=total(state+roles),
                    input_wires_excluding_roles=total(initial-state-roles),
                    execution_wires=total(lengths-initial-decisions),tool_calls=total(decisions-1),
                    first=n(idx==0),after_one_or_more=n(idx>0),
                    after_five_or_more=n(idx>=5),after_ten_or_more=n(idx>=10),
                    earlier_known_report=n(age>0),known_report_after_gap=n(age>=2),
                    max_gap=int(age[mask].max()),known_report_lag_histogram=np.bincount(age[mask])[1:].tolist(),
                    active_claim=n(claims>0),multiple_claims=n(claims>=2),
                    first_with_claim=n((idx==0)&(claims>0)),both=n((claims>0)&(nodes>0)),
                    neither=n((claims==0)&(nodes==0)),after_one_with_claim=n((idx>0)&(claims>0)),
                    claim_histogram=np.bincount(claims[mask]).tolist(),
                    nonparticipant=n(entities>0),multiple_nonparticipants=n(entities>1),
                    mention=n(mentions>0),pending_dialogue=n(pending>0),
                    nodes=n(nodes>0),first_with_nodes=n((idx==0)&(nodes>0)),focus=n(focus>0),
                    state_wires=distribution(state+roles),active_claims=distribution(claims),
                    node_count=distribution(nodes),prefix_wires=distribution(initial))
    result=dict(all=summary(train),drawing=summary(train[draw[train]]),other=summary(train[~draw[train]]))
    if 'dev' in d:
        # Reproduce the actual weighted order through the last published pass,
        # including repetitions. No updates to model parameters.
        root=Path(os.environ['R'])/'seed-731/twice-wireVSS'
        model=json.loads((root/'selected.json').read_bytes())
        sampler=SimpleNamespace(lens=lengths, indices=partial(indices,d['module'],d['weights'],d['dev']))
        examples=[]
        for epoch,digest in enumerate(model['orders'][:model['selected']]):
            ids=np.concatenate(Data.order(sampler,False,epoch))
            require(not d['dev'][ids].any() and sha256(ids.astype('<i4').tobytes()).hexdigest()==digest,
                    'Training order changed')
            examples.append(ids)
        result.update(archive=model['archive'],passes=len(examples),presentations=summary(np.concatenate(examples)))
    return result


if __name__=='__main__':
    info,menu=source('typed')
    folder=Path(sys.argv[1])
    path=DEST/'typed'/'wire.npz'
    require(sha(path)==info['arrays'][path.name],'Changed training input')
    with np.load(path,allow_pickle=False) as d:
        old=audit({k:d[k] for k in d.files if k!='digest'},menu)
    new=encode(folder/'groups.jsonl',json.loads((folder/'report.json').read_bytes()),menu)
    print(json.dumps(dict(original_sha256=info['arrays'][path.name],extra_sha256=sha(folder/'groups.jsonl'),
                          original=old,extra=audit(new,menu)),indent=2))
