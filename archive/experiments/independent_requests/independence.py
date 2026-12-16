"""An evaluator can move whole disjoint exchanges. The public observer sees only earned text."""
from itertools import combinations
from pathlib import Path
import os

import collect_actions as c
from archive import files
from score_actions import q
from wirevm.tools.intervention import Act,Kind
from wirevm.tools.message_batch import observation

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['SDATA'])
PLAN = q.sha((HERE/'protocol.md').read_bytes())


def keys(turn,opening=False):
    out = set()
    for f in turn['frames']:
        for a in f['actions']:
            if a['act']!='INFORM':
                if opening:
                    continue
                return None
            k = f['service'],a['slot']
            if k in out and not opening:
                return None
            out.add(k)
    return out


def block(turns,steps):
    supplied = keys(turns[0],True)
    first = None
    n = 0
    for i,step in enumerate(steps):
        if step.kind!=Kind.REQUEST or step.examples or not step.action:
            break
        act = step.action
        if first is not None and first!=act.service:
            break
        first = act.service
        target = {(first,k) for k in act.fields}
        if supplied & target or keys(turns[2*i+2])!=target:
            break
        supplied.update(target)
        n += 1
    return n if n>1 else 0


def setup(split):
    global width
    c.init(split)
    width = {}
    if split=='soda':
        return
    for _,name,group in files((split,)):
        if name=='schema.json':
            continue
        for row in group:
            uid = row['dialogue_id']
            width[uid] = block(row['turns'],c.records[uid])
    assert width.keys()==c.records.keys()


def opening(uid):
    text = c.p.ds[uid][0][0]
    return text,c.p.syntax[text]


def response(uid,taken,reverse=False):
    def get(i):
        text = c.p.ds[uid][2*i+2][0]
        return text,c.p.syntax[text]
    return observation([get(i) for i in (taken[::-1] if reverse else taken)])


def branches(steps,n,remaining,choices):
    """Map offered indices to consumed source indices. Zero cannot advance."""
    if remaining[0]>=n:
        i = remaining[0]
        target = c.match(choices,steps[i])
        return {target:(i,)} if target else {}
    indices = [i for i in remaining if i<n]
    offered = {a:j for j,a in enumerate(choices) if a.kind==Kind.REQUEST}
    assert len(offered)==sum(a.kind==Kind.REQUEST for a in choices)
    options = {}
    for size in range(1,min(len(indices),c.MAX_FIELDS)+1):
        for group in combinations(indices,size):
            fields = [k for i in group for k in steps[i].action.fields]
            if len(fields)>c.MAX_FIELDS:
                continue
            a = Act.ask(steps[group[0]].action.service,fields)
            if a in offered:
                assert offered[a] not in options
                options[offered[a]] = group
    return options


def consume(remaining,taken):
    if not taken or len(set(taken))!=len(taken) or not set(taken)<=set(remaining):
        raise ValueError('invalid source consumption')
    return tuple(i for i in remaining if i not in taken)
