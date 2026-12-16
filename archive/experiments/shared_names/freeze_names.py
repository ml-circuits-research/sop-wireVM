"""Freeze alternative decisions on affected prefixes. Untouched prefixes inherit the parent."""
from multiprocessing import get_context
import json
import torch
import numpy as np

from views import names,PLAN,OUT,HERE,sha,SPLITS
from transition_scores import q,sealed,HERE as PARENT
from pack_transitions import key
from wirevm.tools.shared_names import interpretations
from wirevm.tools.joint_transition import TransitionScorer

ARMS = ('original','late','early')
WEIGHTS = HERE.parents[1]/'models/toolVSS/transition-scores.npz'


def setup(split):
    global table,scorer,syntax
    q.setup(split)
    ref = q.load(HERE/'views.json')
    assert ref['train']==sha((HERE/'training.json').read_bytes())
    assert ref['reader']==q.load(PARENT.parent/'first_operation/test.json')['readings']['reader']
    blob = (OUT/(split+'-readings.json')).read_bytes()
    assert sha(blob)==ref[split]['sha256']
    syntax = json.loads(blob)
    table = names()
    assert sha(WEIGHTS.read_bytes())==q.load(PARENT/'fit.json')['scores']['sha256']
    scorer = TransitionScorer.load(WEIGHTS)


def tasks(split):
    data,choices = sealed(split)
    start = 0
    for n,steps in data:
        yield n,steps,choices[start:start+len(steps)]
        start += len(steps)
    assert start==len(choices)


def inspect(prefix,old,choice):
    original,alt,indices,actions,edits = interpretations(q.policy,scorer,table,prefix,syntax.__getitem__)
    assert indices[0]==choice[1] and old[:2]==[original.move,original.serial]
    assert original.move==alt.move
    for x,y,ref in zip(original.decisions,alt.decisions,old[2],strict=True):
        method,*r = key(x)
        assert [list(method),*r]==ref
        assert method==y.projection.contract.name and x.projection.movement==y.projection.movement
    # Only the completeness indicator can change within the visible selector features.
    np.testing.assert_array_equal(original.features[:,1:original.width],alt.features[:,1:alt.width])
    result = [len(prefix)-1, indices[2], alt.serial,
              *(a[1] if a else None for a in actions[1:]),
              [[list(e.phrase),e.value] for e in edits]]
    return result,actions


def project(task):
    n,steps,choices = task
    prefix = []
    affected = []
    active = False
    for j,(text,obs) in enumerate(q.ds[n]):
        if text is None:
            break
        prefix.append((text,q.syntax[text],obs))
        if obs:
            active = False
        if j%2:
            continue
        active = active or bool(table.edits(text,q.syntax[text],j))
        if active:
            changed,_ = inspect(prefix,steps[j//2],choices[j//2])
            assert changed[-1]
            affected.append(changed)
    return n,affected


if __name__=='__main__':
    torch.set_num_threads(1)
    report = dict(protocol=PLAN,views=sha((HERE/'views.json').read_bytes()),
                  previous=sha((PARENT/'frozen.json').read_bytes()),arms=ARMS)
    for split in SPLITS:
        setup(split)
        jobs = list(tasks(split))
        with get_context('fork').Pool(14) as pool:
            changed = pool.map(project,jobs,chunksize=6)
        blob = json.dumps(changed,separators=(',',':')).encode()
        (OUT/(split+'-choices.json')).write_bytes(blob)
        report[split] = dict(sha256=sha(blob),dialogues=sum(bool(r) for _,r in changed),
                             prefixes=sum(len(r) for _,r in changed))
        print(split,report[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(report,indent=2)+'\n')


def changes(split):
    ref = q.load(HERE/'frozen.json')
    assert ref['protocol']==PLAN and ref['arms']==list(ARMS)
    assert ref['views']==sha((HERE/'views.json').read_bytes())
    assert ref['previous']==sha((PARENT/'frozen.json').read_bytes())
    blob = (OUT/(split+'-choices.json')).read_bytes()
    assert sha(blob)==ref[split]['sha256']
    for (n,steps,ids),(uid,rows) in zip(tasks(split),json.loads(blob),strict=True):
        assert n==uid
        yield n,steps,ids,{r[0]:r for r in rows}
