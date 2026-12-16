"""Separate the opportunities for argument learning, nomination and selection."""
from collections import Counter,defaultdict
from itertools import permutations
from multiprocessing import get_context
import json
from pathlib import Path
import os

import torch
from prepare_pending import logs,joint
from replay_pending import q,r,BRANCH,message
from wirevm.tools.conditional_action import alternatives
from wirevm.tools.conditional_reads import ConditionalReads
from wirevm.tools.joint_transition import transitions
from wirevm.tools.operation_changes import ObservationFrame
from score_changes import rows_from

HERE=Path(__file__).resolve().parent
STORE=Path(os.environ['XDATA'])


def project(actor,messages):
    history=[]
    for text,sop in messages:
        if history:
            history.append(('',None,None))
        history.append((text,sop,None))
    binding=actor.names.alternate(history,actor.names.episode(history),actor.read)
    opts=transitions(actor.parent,history,binding_view=binding)
    frame=ObservationFrame(actor.parent,binding,actor.table)
    spaces=[frame.project(d) for d in opts.decisions]
    return history,opts,spaces


@torch.inference_mode()
def measure(uid):
    n=depth[uid]
    target,args,_=q.ds[uid][2*n+1][1]
    output=[]
    for i,order in enumerate(permutations(range(1,n+1))):
        messages=[message(uid,0)]+[message(uid,j) for j in order]
        h,options,spaces=project(actor,messages)
        pairs,_=alternatives(spaces,actor.revision,actor.boundary)
        call=actor.propose(h)
        selected=call and call.projection.contract.name==target and call.values==args
        assert bool(selected)==bool(prior[uid,i]['forced_read'])
        index=next((j for j,d in enumerate(options.decisions) if d.projection.contract.name==target),None)
        if index is None:
            assert not selected
            output.append((0,0,0,0))
            continue
        table={a.key:set(a.values) for a in spaces[index].axes}
        represent=all(k in table and v in table[k] for k,v in args.items())
        available=bool(pairs[index].label(args))
        assert bool(selected)<=available<=represent
        output.append((1,int(represent),int(available),int(bool(selected))))
    return uid,output


def load(split):
    global depth,prior,actor
    r.names.setup(split)
    bundle=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(bundle.read_bytes())==q.load(r.PARENT)['file']['sha256']
    actor=ConditionalReads.load(bundle,q.policy,r.names.syntax.__getitem__)
    depth={uid:len(steps)-1 for uid,turns,steps in logs(split) if joint(turns,steps)}
    ref=q.load(HERE.parent/'partial_answers/results.json')[split]['branch']
    priors=rows_from('partial-answers-'+split+'-branch',ref['manifest'],BRANCH)
    prior={(row['dialogue'],row['order']):row for row in priors}
    assert len(depth)==ref['n']


def analyze(split):
    load(split)
    counts=defaultdict(Counter)
    with get_context('fork').Pool(12) as pool:
        for uid,steps in pool.imap(measure,depth,chunksize=3):
            labels=['all']
            if prior[uid,0]['opening']:
                labels.append('opened')
            for k in ('parent','unassigned','current','change'):
                if prior[uid,0]['opening'] and all(prior[uid,i][k+'_matched']==depth[uid]-1 for i in range(len(steps))):
                    labels.append(k)
            for mode in labels:
                counts[mode]['contexts']+=1
                for field,v in zip(('nominated','values','offered','exact'),zip(*steps),strict=True):
                    counts[mode][field]+=int(all(v))
                    counts[mode][field+'_any']+=int(any(v))
    return counts


if __name__=='__main__':
    torch.set_num_threads(1)
    data={}
    for split in ('dev','test'):
        data[split]=analyze(split)
        print(split,data[split],flush=True)
    (HERE/'opportunity.json').write_text(json.dumps(data,indent=2)+'\n')
