"""Trace groundings obtained by a request. Training-only diagnostic, with no policy use."""
import argparse
from collections import Counter
from multiprocessing import get_context
import json
import torch
import collect as c
from arena import Arena


def recover(uid):
    view=c.views[c.p.side(uid) if c.population=='train' else 0]
    arena=Arena(c.p.ds[uid],c.p.syntax)
    (method,gold)=arena.goal
    nodes=by_id[uid]
    out=[]
    def visit(index,asked):
        order,_,steps=nodes[index]
        obs=view.observe([arena.messages[i] for i in (0,*order)],asked)
        values=obs.bindings.get(method)
        active={a.role for a in asked}
        strict=order==list(range(2,arena.end,2))
        exact=any(s[3] for s in steps)
        reachable=exact
        correct=0
        if values is not None:
            correct=sum(values.get(k)==gold[k] for k in active)
            repaired=values|{k:gold[k] for k in active}
            contract=view.policy.base.policy.catalog.methods[view.policy.base.policy.catalog.indices[method]]
            reachable=repaired==gold and set(contract.required)<=repaired.keys()
            assert bool(exact)==(values==gold and set(contract.required)<=values.keys())
        latest=bool(asked and values is not None and values.get(asked[-1].role)==gold[asked[-1].role])
        out.append((index,len(asked),int(strict),int(values is not None),int(exact),int(reachable),correct,int(latest)))
        for j,(*_,child,event) in enumerate(steps):
            if child>=0:
                query=obs.choices[j]
                assert query.role==steps[j][1] and list(query.method)==steps[j][0]
                visit(child,(*asked,query))
    visit(0,())
    assert len(out)==len(nodes)
    return uid,out


def report(raw):
    stats=Counter()
    for uid,rows in raw:
        stats['dialogues']+=1
        for idx,n,strict,present,exact,reachable,count,latest in rows:
            if n:
                stats['answered']+=1
                stats['method_present']+=present
                stats['latest_bound']+=latest
                stats['correct_for_all_questions']+=int(count==n)
        for k,subset in [('any',rows),('strict',[a for a in rows if a[2]])]:
            stats[k+'_offered']+=int(any(a[4] for a in subset))
            stats[k+'_oracle']+=int(any(a[5] for a in subset))
    return stats


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('split',choices=('train','dev','test'))
    split=parser.parse_args().split
    torch.set_num_threads(1)
    c.init(split)
    by_id={uid:nodes for uid,_,_,nodes in c.load(split)[1]}
    with get_context('fork').Pool(14) as pool:
        rows=pool.map(recover,by_id,chunksize=8)
    blob=json.dumps(rows,separators=(',',':')).encode()
    (c.STORAGE/(split+'-addresses.json')).write_bytes(blob)
    result=dict(design=c.q.sha((c.HERE/'addresses.md').read_bytes()),sha256=c.q.sha(blob),totals=report(rows))
    (c.HERE/(split+'-addresses.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(split,result)
