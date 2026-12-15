"""Collect integer evidence masks for every missing value in previously frozen nominations."""
from collections import Counter,defaultdict
from multiprocessing import get_context
from pathlib import Path
import os
import json

import torch

from transition_scores import q,HERE as PARENT,rows_from,HEAD,sealed,publish
from wirevm.tools.joint_transition import bind
from probe import TYPES,COMPARISONS,observe,match,compare,category

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['TDATA'])
PLAN = q.sha((HERE/'protocol.md').read_bytes())
COLUMNS = ('dialogue','turn','field','required','type','mask','population')+tuple('null_'+k for k in COMPARISONS)
OLD = ('dialogue','turn','wrong','omissions','replacements','extra','absent')


def eligible(split):
    prior = q.load(PARENT/'coverage.json')[split]
    r = rows_from('joint-coverage-'+split,prior['manifest'],OLD)
    return {(a['dialogue'],a['turn']):a['absent'] for a in r if a['absent']}


@torch.inference_mode()
def extract(task):
    uid,steps = task
    prefix = []
    core = q.policy.base.policy.dialogue
    machine = core.interpreter
    out,examples = [],[]
    for j,(text,obs) in enumerate(q.ds[uid]):
        if (uid,j-1) in gaps:
            assert obs and j%2
            method,gold = obs[:2]
            c = q.methods[method]
            name,args,full,transaction,local = next(x for x in steps[j//2][2] if tuple(x[0])==method)
            ctx = machine.context(prefix)
            d,_ = bind(q.policy,prefix,ctx,c,local)
            assert (args,full,transaction)==(d.values,d.complete,c.transactional)
            history = observe(prefix,ctx[0],d,q.policy.base.evidence.origin)
            missed = [(k,v) for k,v in sorted(gold.items()) if args.get(k)!=v and
                      all(v!=a.value for a in d.projection.grid[k])]
            assert len(missed)==gaps[uid,j-1]
            for k,v in missed:
                spec = core.sources.fields[c.service][k]
                query = match(*history,k,spec,core.sources.defaults[method].get(k))
                flags = compare(query,v,population[method,k],personal[uid][method,k])
                out.append((uid,j-1,ids[method,k],int(k in c.required),TYPES.index(category(spec,v)),*flags))
                examples.append([uid,j-1,method,k,v,flags[0],args.get(k)])
        prefix.append((text,q.syntax[text],obs))
    return out,examples


def collect(split):
    global gaps,population,personal,ids
    gaps = eligible(split)
    q.setup(split)
    population = defaultdict(Counter)
    personal = {}
    for uid,series in q.ds.items():
        personal[uid] = defaultdict(Counter)
        for _,obs in series:
            if obs:
                for k,v in obs[1].items():
                    population[obs[0],k][v] += 1
                    personal[uid][obs[0],k][v] += 1
    ids = {key:i for i,key in enumerate(sorted((c.name,k) for c in q.methods.values()
                                               for k in c.required+c.optional))}
    tasks,_ = sealed(split)
    needed = {n for n,_ in gaps}
    rows,examples = [],[]
    with get_context('fork').Pool(12) as pool:
        for r,e in pool.imap(extract,[a for a in tasks if a[0] in needed],chunksize=6):
            rows.extend(r)
            examples.extend(e)
    assert len(rows)==sum(gaps.values())
    # Local inspection only. Do not publish strings or pass these labels to any policy.
    (STORE/(split+'-review.json')).write_text(json.dumps(examples))
    return rows


if __name__=='__main__':
    torch.set_num_threads(1)
    for split in ('dev','test'):
        rows = collect(split)
        (STORE/(split+'.json')).write_text(json.dumps(rows))
        print(split,len(rows),flush=True)
