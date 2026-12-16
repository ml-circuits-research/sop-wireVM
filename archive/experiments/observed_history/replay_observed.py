"""Compare selectors on the same menus, with and without historical system utterances."""
import json
from multiprocessing import get_context
from time import perf_counter

import torch

from train_observed import original, q, pack, STORE, HERE, PLAN
from hidden import selector
from wirevm.tools.joint_transition import transitions, TransitionScorer

ARMS = ('retained','observed')


def models():
    meta = q.load(HERE/'fit.json')
    path = STORE/'observed.npz'
    assert meta['protocol']==PLAN and meta['model']['sha256']==q.sha(path.read_bytes())
    return selector(),TransitionScorer.load(path)


@torch.inference_mode()
def recorded(split):
    archive, groups = pack.arrays(split)
    _,x,mask = original.tensors(archive)
    scores = []
    for model in voters:
        ids = [model.choose(model(x[b],mask[b])) for b in torch.arange(len(x)).split(1024)]
        scores.append(torch.cat(ids).tolist())
    assert len(scores)==2 and [uid for uid,_ in groups]==list(q.ds)
    return list(zip(*scores,strict=True))


@torch.inference_mode()
def hidden(uid):
    turns = q.ds[uid]
    prefix, steps = [],[]
    active = [True]*len(voters)
    for t in range(0,len(turns),2):
        text = turns[t][0]
        prefix.append((text,q.syntax[text],None))
        options = transitions(q.policy,prefix)
        ids = [model.pick(options) for model in voters]
        actions = [options.action(i) for i in ids]
        # Look at the demonstration only after both predictions are final.
        call = turns[t+1][1]
        target = pack.label(list(map(pack.key,options.decisions)),call)
        tx = [int(bool(a) and q.methods[a[0]].transactional) for a in actions]
        steps.append([ids,tx,target])
        active = [live and a==(call[:2] if call else None)
                  for live,a in zip(active,actions,strict=True)]
        if not any(active):
            break
        selected = actions[active.index(True)]
        assert all(not live or a==selected for live,a in zip(active,actions,strict=True))
        prefix.append(('',None,(*selected,call[2]) if selected else None))
    return steps


if __name__=='__main__':
    torch.set_num_threads(1)
    voters = models()
    frozen = dict(protocol=PLAN,arms=ARMS,fit=q.sha((HERE/'fit.json').read_bytes()))
    for split in pack.SPLITS:
        start = perf_counter()
        q.setup(split)
        visible = recorded(split)
        with get_context('fork').Pool(14) as pool:
            shadow = list(pool.imap(hidden,q.ds,chunksize=6))
        blob = json.dumps([visible,shadow],separators=(',',':')).encode()
        (STORE/(split+'-decisions.json')).write_bytes(blob)
        frozen[split] = dict(sha256=q.sha(blob),order=q.sha(json.dumps(list(q.ds)).encode()),
                             archive=q.sha((pack.HERE/(split+'.json')).read_bytes()))
        print(split,round(perf_counter()-start,2),flush=True)
    (HERE/'frozen.json').write_text(json.dumps(frozen,indent=2)+'\n')
