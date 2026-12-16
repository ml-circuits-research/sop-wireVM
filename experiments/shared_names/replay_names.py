"""Recompute decisions from the opening without exposing later observations."""
from multiprocessing import get_context
import json
import numpy as np
import torch

import freeze_names as f
from freeze_names import ARMS,HERE,SPLITS,q


def replay(task):
    n,steps,ids,diff = task
    turns = q.ds[n]
    active = set(range(len(ARMS)))
    prefix = []
    calls = [0]*len(ARMS)
    wrong = calls.copy()
    tx = calls.copy()
    proposals = calls.copy()
    for t in range(0,len(turns),2):
        user = turns[t][0]
        prefix.append((user,q.syntax[user],None))
        row,actions = f.inspect(prefix,steps[t//2],ids[t//2])
        if row[-1]:
            assert row==diff[t]
        else:
            assert t not in diff and actions[0]==actions[1]==actions[2]
        system,obs = turns[t+1]
        for i in tuple(active):
            pred = actions[i]
            proposals[i] += int(bool(pred))
            if pred!=(obs[:2] if obs else None):
                active.remove(i)
                wrong[i] = int(bool(pred))
                tx[i] = int(bool(pred) and q.methods[pred[0]].transactional)
            elif pred:
                calls[i] += 1
        if not active:
            break
        chosen = actions[min(active)]
        assert all(actions[i]==chosen for i in active)
        if system is not None:
            prefix.append((system,q.syntax[system],(*chosen,obs[2]) if chosen else None))
    return t//2+1,[[int(i in active) for i in range(3)],calls,wrong,tx,proposals]


if __name__=='__main__':
    torch.set_num_threads(1)
    report = dict(arms=ARMS)
    for split in SPLITS:
        f.setup(split)
        tasks = list(f.changes(split))
        with get_context('fork').Pool(14) as pool:
            rows = pool.map(replay,tasks,chunksize=6)
        arrays = np.sum([a for _,a in rows],axis=0)
        result = dict(zip(('complete','replayed','first_wrong','first_transaction','proposals'),arrays.tolist()))
        if split=='soda':
            result = dict(proposals=result['proposals'],transactional=result['first_transaction'])
        else:
            del result['proposals']
        report[split] = dict(result,dialogs=len(rows),prefixes=sum(n for n,_ in rows))
        print(split,report[split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
