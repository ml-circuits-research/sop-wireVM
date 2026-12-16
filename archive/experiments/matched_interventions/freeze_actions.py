"""Seal the actions selected independently at every reachable public position."""
import json
import numpy as np
import torch

from fit_actions import HERE,STORE,PLAN,SPLITS,ARMS,q,load,models
from wirevm.tools.intervention import Menu


def choose(pair,menu):
    masked = menu.masked()
    answers = []
    for scorer,view in ((pair[0],masked),(pair[1],menu),(pair[1],masked)):
        scores,_ = scorer.decide(view)
        if not np.isfinite(scores).all():
            raise ValueError('nonfinite score')
        best = np.flatnonzero(scores==scores.max())
        answers.append(int(best[0]) if len(best)==1 else 0)
    return answers


def predict(split,pair):
    x,groups,memory = load(split)
    answers = []
    offset = 0
    for *_,steps in groups:
        for j,step in enumerate(steps):
            count = step[0]
            menu = Menu((),x[offset:offset+count],memory)
            decision = choose(pair,menu)
            if not j:
                assert decision[1]==decision[2] and not menu.features[:,memory:].any()
            answers.append(decision)
            offset += count
    assert offset==len(x)
    raw = json.dumps(answers,separators=(',',':')).encode()
    (STORE/(split+'-choices.json')).write_bytes(raw)
    return dict(input=q.sha((HERE/(split+'.json')).read_bytes()),sha256=q.sha(raw),positions=len(answers))


def sealed(split):
    frozen = q.load(HERE/'frozen.json')
    assert frozen['protocol']==PLAN and frozen['arms']==list(ARMS)
    assert frozen['fit']==q.sha((HERE/'fit.json').read_bytes())
    assert frozen[split]['input']==q.sha((HERE/(split+'.json')).read_bytes())
    b = (STORE/(split+'-choices.json')).read_bytes()
    assert q.sha(b)==frozen[split]['sha256']
    return json.loads(b)


if __name__=='__main__':
    torch.set_num_threads(1)
    pair = tuple(models())
    record = dict(protocol=PLAN,arms=ARMS,fit=q.sha((HERE/'fit.json').read_bytes()))
    for name in SPLITS:
        record[name] = predict(name,pair)
        print(name,record[name]['positions'],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(record,indent=2)+'\n')
