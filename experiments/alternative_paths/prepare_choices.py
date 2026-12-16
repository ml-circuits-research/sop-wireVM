"""Preserve every parent proposal and append cross-fitted argument evidence."""
import json
from multiprocessing import get_context
from time import perf_counter
import numpy as np
import torch

from fold_arguments import HERE, STORE, DESIGN, q, pack, fold_model
from collect_changes import associations
from fit import OBS
from wirevm.tools.joint_transition import transitions
from wirevm.tools.operation_changes import ObservationFrame
from wirevm.tools.conditional_action import alternatives


@torch.inference_mode()
def record(uid):
    turns = pack.ds[uid]
    held = pack.side(uid)
    policy = pack.parent.policies[held]
    prefix,spaces,steps = [],[],[]
    for j in range(0,len(turns),2):
        text = turns[j][0]
        prefix.append((text,pack.syntax[text],None))
        options = transitions(policy,prefix)
        frame = ObservationFrame(policy,prefix,tables[held])
        spaces.extend(frame.project(d) for d in options.decisions)
        steps.append(options)
        prefix.append(('',None,turns[j+1][1]))
    pairs,x = alternatives(spaces,nets[held],boundary)
    goals = []
    i = 0
    for j,options in enumerate(steps):
        call = turns[2*j+1][1]
        y = int(call is not None)
        version = 0
        for k,d in enumerate(options.decisions,2):
            if call and d.projection.contract.name==call[0]:
                y = k
                version = pairs[i].label(call[1])
            i+=1
        old = pack.label(list(map(pack.key,options.decisions)),call)
        goals.append((y,version,old))
    assert i==len(pairs)
    return uid,np.concatenate([o.features for o in steps]),x,goals


if __name__=='__main__':
    torch.set_num_threads(1)
    start = perf_counter()
    pack.init('train')
    meta = q.load(HERE.parent/'observed_history/fit.json')
    assert meta['inputs']==q.sha((OBS/'train.npz').read_bytes())
    assert meta['targets']==q.sha((OBS/'targets.json').read_bytes())
    with np.load(OBS/'train.npz',allow_pickle=False) as z:
        old,offsets = z['features'],z['steps']
    parent = q.load(OBS/'targets.json')
    assert [r[0] for r in parent]==list(pack.ds)
    nets = [fold_model(k) for k in (0,1)]
    boundary = q.load(HERE/'folds.json')['boundary']
    tables = [associations(k) for k in (0,1)]
    evidence,labels,layout = [],[],[]
    count=0
    with get_context('fork').Pool(15) as pool:
        for j,(uid,x,feat,goals) in enumerate(pool.imap(record,pack.ds,chunksize=5)):
            n = len(goals)
            assert parent[j]==[uid,[g[2] for g in goals]],uid
            assert len(x)==len(feat)
            assert np.array_equal(x,old[offsets[count]:offsets[count+n]]),uid
            count+=n
            evidence.append(feat)
            labels.extend(goals)
            layout.append(n)
            if (j+1)%500==0:
                print(j+1,count,round(perf_counter()-start,1),flush=True)
    data = np.concatenate(evidence)
    y = np.asarray(labels,np.int64)
    assert np.isfinite(data).all() and count==164982 and len(data)==779969
    assert np.all((y[:,0]>0)==(y[:,2]>0))
    index = np.flatnonzero(y[:,0]>=2)
    proposed = offsets[index]+y[index,0]-2
    assert (proposed<offsets[index+1]).all()
    v = y[index,1]
    assert (data[proposed[v>0],v[v>0]-1]==1).all()
    assert np.array_equal(y[index,2]>1,(v==2)|((v==1)&(data[proposed,2]>0)))
    out = STORE/'train.npz'
    np.savez(out,features=data,goals=y[:,:2],lengths=layout)
    result = dict(protocol=DESIGN,folds=q.sha((HERE/'folds.json').read_bytes()),
                  parent=meta['inputs'],sha256=q.sha(out.read_bytes()),positions=count,
                  dialogues=len(layout),methods=len(data),features=data.shape[1],
                  wait=int(sum(y[:,0]==0)),absent_method=int(sum(y[:,0]==1)),
                  arguments=np.bincount(v,minlength=3).tolist())
    (HERE/'training.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)
