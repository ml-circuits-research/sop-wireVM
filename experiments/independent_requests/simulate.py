"""Follow only actions actually chosen by each policy. The host owns all latent sources."""
import json
from multiprocessing import get_context

import numpy as np
import torch

import independence as env
from independence import q,c,HERE,STORE,PLAN,Kind
from fit_actions import SPLITS
from learn_routes import FIT,policies

SEALED = HERE/'sealed.json'
ARMS = ('recorded','augmented')
ORDERS = ('original','reverse')


def eligible(steps,width,left,action):
    """Independent inverse lookup for one chosen action, without enumerating alternatives."""
    j = left[0]
    if j>=width:
        return (j,) if action==steps[j].action and not steps[j].examples else ()
    if action.kind!=Kind.REQUEST or action.service!=steps[j].action.service:
        return ()
    asking = set(action.fields)
    found = tuple(i for i in left if i<width and set(steps[i].action.fields)<=asking)
    available = {k for i in found for k in steps[i].action.fields}
    return found if available==asking else ()


def public_choice(menu,model):
    scores,_ = model.decide(menu)
    assert np.isfinite(scores).all()
    high = np.flatnonzero(scores==scores.max())
    pick = int(high[0]) if len(high)==1 else 0
    return pick


def live(uid):
    # Cache identical public inputs across policies within a dialogue.
    menus = {}
    def decision(history,own,arm):
        key = tuple(history),tuple(own)
        if key not in menus:
            menus[key] = c.views[0].observe(history,own),{}
        menu,choices = menus[key]
        if arm not in choices:
            choices[arm] = public_choice(menu,models[arm])
        return menu,choices[arm]

    def run(arm,reverse):
        history,own,events = [env.opening(uid)],[],[]
        steps = c.records.get(uid,())
        left = tuple(range(len(steps)))
        width = env.width.get(uid,0)
        while True:
            menu,pick = decision(history,own,arm)
            action = menu.choices[pick]
            assert action.follows(own[-1] if own else None)
            taken = ()
            if steps:
                taken = eligible(steps,width,left,action)
                assert taken==env.branches(steps,width,left,menu.choices).get(pick,())
            mask = sum(1<<i for i in taken)
            events.append([len(menu.choices),pick,int(action.kind)+4*int(action.transactional),mask])
            if not taken:
                break
            left = env.consume(left,taken)
            if not left:
                assert action.kind==Kind.OPERATION and action==steps[-1].action
                break
            assert action.kind in (Kind.REQUEST,Kind.CONFIRM)
            history.append(env.response(uid,taken,reverse))
            own.append(action)
        return events
    return env.width.get(uid,0),[run(arm,reverse) for arm in range(len(models)) for reverse in (False,True)]


if __name__=='__main__':
    torch.set_num_threads(1)
    models = policies()
    records = dict(protocol=PLAN,fit=q.sha(FIT.read_bytes()),arms=ARMS,orders=ORDERS)
    for split in SPLITS:
        env.setup(split)
        with get_context('fork').Pool(14) as pool:
            paths = pool.map(live,c.p.ds,chunksize=6)
        data = json.dumps(paths,separators=(',',':')).encode()
        (STORE/(split+'.json')).write_bytes(data)
        records[split] = dict(episodes=len(paths),sha256=q.sha(data))
        print(split,records[split],flush=True)
    SEALED.write_text(json.dumps(records,indent=2)+'\n')
