"""Check each actual choice from the opening, stopping the branch before any unearned reply."""
import json
from multiprocessing import get_context
import torch

import collect_actions as c
from freeze_actions import HERE,STORE,PLAN,SPLITS,ARMS,q,load,models,sealed,choose
from wirevm.tools.intervention import Kind


def episode(uid):
    series = c.p.ds[uid]
    history,own,trace = [],[],[]
    live = [True]*len(ARMS)
    while any(live):
        i = len(own)
        text = series[2*i][0]
        history.append((text,c.p.syntax[text]))
        menu = c.position(uid,history,own)
        decisions = choose(pair,menu)
        # The checker alone reads the next log entry after the decision.
        expected = c.records[uid][i] if uid in c.records else None
        target = c.match(menu.choices,expected) if expected else 0
        trace.append([target,*[d if active else -1 for d,active in zip(decisions,live,strict=True)]])
        live = [active and d==target and d!=0 for d,active in zip(decisions,live,strict=True)]
        if not any(live):
            break
        selected = menu.choices[decisions[live.index(True)]]
        assert selected==expected.action and not expected.examples
        if selected.kind==Kind.OPERATION:
            assert selected.follows(own[-1] if own else None)
            break
        own.append(selected)
    return trace


def validate(trace,steps,answers):
    live = [True]*len(ARMS)
    reached = []
    for step,pred in zip(steps,answers,strict=True):
        if not any(live):
            break
        goal = step[1]
        reached.append([goal,*[p if active else -1 for p,active in zip(pred,live,strict=True)]])
        live = [active and p==goal and p!=0 for p,active in zip(pred,live,strict=True)]
    assert trace==reached
    return len(trace)


if __name__=='__main__':
    torch.set_num_threads(1)
    pair = tuple(models())
    book = dict(protocol=PLAN,frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in SPLITS:
        c.init(split)
        _,groups,_ = load(split)
        answers = iter(sealed(split))
        paths = []
        with get_context('fork').Pool(14) as pool:
            for i,(actual,group) in enumerate(zip(pool.imap(episode,c.p.ds,chunksize=8),groups,strict=True)):
                steps = group[-1]
                validate(actual,steps,[next(answers) for _ in steps])
                paths.append(actual)
        assert next(answers,None) is None
        blob = json.dumps(paths,separators=(',',':')).encode()
        (STORE/(split+'-live.json')).write_bytes(blob)
        book[split] = dict(episodes=len(paths),positions=sum(map(len,paths)),sha256=q.sha(blob))
        print(split,book[split],flush=True)
    (HERE/'sequential.json').write_text(json.dumps(book,indent=2)+'\n')
