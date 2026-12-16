"""Separate public choices from an evaluator which has the private transcript."""
from multiprocessing import get_context
import json

import numpy as np
import torch

import collect_actions as c
from archive import Kind, HERE, STORE
from learn_replies import DESIGN, q, models
from fit_actions import models as selectors, SPLITS
from wirevm.tools.reply_binding import alternatives

ARMS = ('prior','blind','addressed','removed')
BASE = ('dialogue','turn','depth','unseen')
COLUMNS = BASE+tuple(a+'_'+k for a in ARMS for k in ('target','index','kind'))
FROZEN = HERE/'reply-replay.json'


def choose(menu):
    score,_ = actor.decide(menu)
    assert np.isfinite(score).all()
    indices = np.flatnonzero(score==score.max())
    return int(indices[0]) if len(indices)==1 else 0


def simulate(uid,ideal):
    """If ideal is false, the next utterance requires the selected public action."""
    positions = []
    messages,own = [],[]
    active = [True]*len(ARMS)
    while any(active):
        i = len(own)
        text = c.p.ds[uid][2*i][0]
        messages.append((text,c.p.syntax[text]))
        menus = alternatives(c.views[0],messages,own,binders)
        choices = [choose(m) if enabled else -1 for enabled,m in zip(active,menus,strict=True)]
        # Nothing below this point can change the current choices.
        expected = c.records[uid][i] if c.records else None
        row = []
        follow = None
        for j,(m,k) in enumerate(zip(menus,choices,strict=True)):
            if not active[j]:
                row.extend((-1,)*3)
                continue
            goal = c.match(m.choices,expected) if expected else 0
            action = m.choices[k]
            row.extend((goal,k,int(action.kind)+4*int(action.transactional)))
            if action.kind==Kind.OPERATION:
                assert action.follows(own[-1] if own else None)
            active[j] = bool(goal and (ideal or goal==k) and expected.kind!=Kind.OPERATION)
            if active[j]:
                selected = m.choices[goal if ideal else k]
                assert selected==expected.action and not expected.examples
                assert follow is None or follow==selected
                follow = selected
        if not i:
            assert all(row[t:t+3]==row[:3] for t in range(3,len(row),3))
        positions.append(row)
        if follow:
            own.append(follow)
    return positions


def supplied(n):
    return simulate(n,True)


def live(n):
    return simulate(n,False)


def trace(rows):
    """Recreate which saved choices were actually reached, with no oracle corrections."""
    out = []
    for path in rows:
        active = [True]*len(ARMS)
        reached = []
        for row in path:
            if not any(active):
                break
            shown = []
            for j in range(len(ARMS)):
                goal,k,kind = row[3*j:3*j+3]
                if active[j]:
                    assert min(goal,k,kind)>=0
                    shown.extend((goal,k,kind))
                    active[j] = bool(goal and goal==k and kind%4!=Kind.OPERATION)
                else:
                    shown.extend((-1,)*3)
            reached.append(shown)
        assert not any(active)
        out.append(reached)
    return out


def digest(x):
    return q.sha(json.dumps(x,separators=(',',':')).encode())


if __name__=='__main__':
    torch.set_num_threads(1)
    _, actor = selectors()
    binders = tuple(models())
    result = dict(design=DESIGN,arms=ARMS,fit=q.sha((HERE/'reply-fit.json').read_bytes()),
                  selector=q.sha((HERE/'fit.json').read_bytes()))
    for split in SPLITS:
        c.init(split)
        with get_context('fork').Pool(14) as pool:
            paths = pool.map(supplied,c.p.ds,chunksize=10)
        checksum = digest(paths)
        (STORE/(split+'-reply-choices.json')).write_text(json.dumps(paths,separators=(',',':')))
        print(split,'choices sealed',checksum,flush=True)
        with get_context('fork').Pool(14) as pool:
            actual = pool.map(live,c.p.ds,chunksize=10)
        assert actual==trace(paths)
        result[split] = dict(choices=checksum,live=digest(actual),dialogues=len(paths),
                             decisions=sum(map(len,actual)),order=digest(list(c.p.ds)))
        print(split,result[split],flush=True)
    FROZEN.write_text(json.dumps(result,indent=2)+'\n')
