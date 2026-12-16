"""Drive the policies from the first message, releasing a result only on a matching proposal."""
import json
from multiprocessing import get_context
from time import perf_counter_ns

import numpy as np
import torch

from transition_scores import ARMS,HERE,SPLITS,q,sealed
from pack_transitions import key,transitions
from learn_transition import fitted


def replay(task):
    n,observations,indices = task
    turns = q.ds[n]
    active = set(range(len(ARMS)))
    times = []
    matched = [0]*len(ARMS)
    wrong = [0]*len(ARMS)
    transaction = wrong.copy()
    prefix = []
    for j in range(0,len(turns),2):
        user = turns[j][0]
        prefix.append((user,q.syntax[user],None))
        start = perf_counter_ns()
        menu = transitions(q.policy,prefix)
        choices = [menu.serial,*(m.pick(menu) for m in scorers)]
        actions = {i:menu.action(choices[i]) for i in active}
        times.append(perf_counter_ns()-start)
        # Compare recomputed selections and argument dictionaries before consulting this reply.
        move,serial,stored = observations[j//2]
        assert (menu.move,menu.serial)==(move,serial)
        for proposal,reference in zip(menu.decisions,stored,strict=True):
            method,*rest = key(proposal)
            assert [list(method),*rest]==reference
        assert choices==indices[j//2],(n,j,choices,indices[j//2])
        system,obs = turns[j+1]
        for i,action in actions.items():
            if action!=(obs[:2] if obs else None):
                active.remove(i)
                if action:
                    wrong[i] = 1
                    transaction[i] = int(menu.decisions[choices[i]-2].projection.contract.transactional)
            elif action:
                matched[i] += 1
        if not active:
            break
        accepted = actions[min(active)]
        assert all(actions[i]==accepted for i in active)
        if system is not None:
            prefix.append((system,q.syntax[system],(*accepted,obs[2]) if accepted else None))
    return [[int(i in active) for i in range(len(ARMS))],matched,wrong,transaction],times


if __name__=='__main__':
    torch.set_num_threads(1)
    scorers = list(fitted())
    summary = dict(arms=ARMS)
    for split in SPLITS:
        q.setup(split)
        data,decisions = sealed(split)
        jobs = []
        offset = 0
        for n,steps in data:
            jobs.append((n,steps,decisions[offset:offset+len(steps)]))
            offset += len(steps)
        assert offset==len(decisions)
        with get_context('fork').Pool(16) as pool:
            out = pool.map(replay,jobs,chunksize=6)
        times = np.array([x for _,t in out for x in t])/1e6
        totals = np.sum([r for r,_ in out],axis=0)
        names = ('complete','replayed','first_wrong','first_transaction')
        record = dict(zip(names,totals.tolist()))
        expected = q.load(HERE/'results.json')[split]
        if split=='soda':
            assert expected['proposals']==record['first_wrong']
            assert expected['transactional']==record['first_transaction']
            del record['complete'],record['replayed']
        else:
            for k in names:
                assert record[k]==expected[k]['totals']
        record.update(dialogues=len(jobs),steps=len(times),median_ms=round(float(np.median(times)),3),
                      p95_ms=round(float(np.quantile(times,.95)),3))
        summary[split] = record
        print(split,record,flush=True)
    (HERE/'replay.json').write_text(json.dumps(summary,indent=2)+'\n')
