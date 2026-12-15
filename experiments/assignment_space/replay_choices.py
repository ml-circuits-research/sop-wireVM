"""Replay each fork from opening. Supply service results only after a matching action."""
import json
from multiprocessing import get_context

import numpy as np
import torch
from measure_space import DECODERS,PARENTS,q,HERE,PARENT,jobs,observations,SPLITS
from fit_space import load_model
from wirevm.tools.assignment_space import project,compare
from wirevm.tools.joint_transition import TransitionScorer,transitions


def replay(item):
    (n,menus,ids),(uid,output) = item
    assert n==uid
    expected = {(j,i):(a,b) for j,i,a,b,*_ in output}
    turns = q.ds[n]
    prefix = []
    active = set(range(len(DECODERS)*len(PARENTS)))
    counts = np.zeros((4,len(active)),int)
    for j in range(0,len(turns),2):
        user = turns[j][0]
        prefix.append((user,q.syntax[user],None))
        menu = transitions(q.policy,prefix)
        choices = [menu.serial,scores.pick(menu)]
        assert choices==ids[j//2][:2]
        actions = {}
        for idx in set(choices):
            if idx<2:
                actions[idx] = (None,None,None)
                continue
            d = menu.decisions[idx-2]
            a,b,_ = compare(project(q.policy,prefix,d),model)
            assert (a.values,b.values)==expected[j,idx]
            assert d.values==menus[j//2][2][idx-2][1]
            assert d.complete and a.complete and b.complete
            actions[idx] = tuple((x.projection.contract.name,x.values) for x in (d,a,b))
        chosen = {k:actions[choices[k//3]][k%3] for k in active}
        answer,obs = turns[j+1]
        for k,action in chosen.items():
            if action!=(obs[:2] if obs else None):
                active.remove(k)
                if action:
                    counts[2,k] = 1
                    counts[3,k] = int(q.methods[action[0]].transactional)
            elif action:
                counts[1,k] += 1
        if not active:
            break
        proposal = chosen[min(active)]
        assert all(chosen[k]==proposal for k in active)
        if answer is not None:
            prefix.append((answer,q.syntax[answer],(*proposal,obs[2]) if proposal else None))
    counts[0,list(active)] = 1
    return counts,j//2+1


if __name__=='__main__':
    torch.set_num_threads(1)
    model = load_model()
    path = PARENT.parents[1]/'models/toolVSS/transition-scores.npz'
    assert q.sha(path.read_bytes())==q.load(PARENT/'fit.json')['scores']['sha256']
    scores = TransitionScorer.load(path)
    report = dict(arms=DECODERS)
    for split in SPLITS:
        q.setup(split)
        tasks = list(zip(jobs(split),observations(split),strict=True))
        with get_context('fork').Pool(16) as pool:
            outcomes = pool.map(replay,tasks,chunksize=8)
        totals = np.sum([x for x,_ in outcomes],axis=0).reshape(4,2,3)
        saved = q.load(HERE/'results.json')[split]
        record = dict(dialogues=len(tasks),steps=sum(y for _,y in outcomes))
        for i,parent in enumerate(PARENTS):
            if split=='soda':
                assert all(totals[2,i]==saved[parent]['proposals'])
                record[parent] = dict(proposals=totals[2,i].tolist())
            else:
                keys = ('complete','replayed','first_wrong','first_transaction')
                record[parent] = dict(zip(keys,totals[:,i].tolist()))
                for k in keys:
                    assert saved[parent][k]['totals']==record[parent][k]
        report[split] = record
        print(split,record,flush=True)
    (HERE/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
