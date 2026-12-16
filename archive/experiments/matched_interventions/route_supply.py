"""Private full-path diagnosis. Keep historical continuations out of policy evaluation."""
from collections import Counter
from multiprocessing import get_context
from itertools import groupby
import argparse
import json

import torch

from archive import HERE, PLAN, MAX_FIELDS, files, Kind
import collect_actions as c
from score_actions import HEADER, rows_from, publish, q
from probe import observe, match, FLAG
from wirevm.tools.joint_transition import transitions

COLS = ('dialogue','first','request','draft','terminal','transaction','unseen','request_mask','draft_mask')
ASK = ('plain','examples','all_fields','private')
BIND = ('offered','recombine','observations','public','missing_value','method','invalid','predecessor')
FAIL = ('none','plain','examples','draft','terminal')
LITERAL = FLAG['user'] | FLAG['converted_user']
FINITE = FLAG['enum'] | FLAG['default']


def requests(split):
    for _, name, group in files((split,)):
        if name == 'schema.json':
            continue
        for row in group:
            seq = []
            for turn in row['turns'][1::2]:
                if any(f.get('service_call') for f in turn['frames']):
                    break
                seq.append(tuple((f['service'], a['slot'], tuple(a['canonical_values']))
                                 for f in turn['frames'] for a in f['actions']
                                 if a['act']=='REQUEST' and a.get('canonical_values')))
            yield row['dialogue_id'], seq


def request_cost(opts, step, hints):
    a = step.action
    if not a or len(a.fields)>MAX_FIELDS:
        return 3
    if step.examples and not hints:
        return 3
    if any(not (set(examples)<=public.get((s,k),set()) or (s,k,examples) in known)
           for s,k,examples in hints):
        return 3
    def eligible(contract):
        return (contract.service == a.service and
                set(a.fields)<=set(contract.required+contract.optional))
    if any(eligible(d.projection.contract) for d in opts.decisions):
        return int(step.examples)
    return 2 if any(eligible(method) for method in c.views[0].catalog) else 3


def cost(opts, prefix, step, last):
    a = step.action
    if not a:
        return 6
    if step.kind == Kind.OPERATION and not a.follows(last):
        return 7
    d = next((x for x in opts.decisions if x.projection.contract.name==(a.service,a.method)),None)
    if not d:
        return 5
    values = dict(a.arguments)
    if d.complete and d.values==values:
        return 0
    missing = {k:v for k,v in values.items() if d.values.get(k)!=v and
               not any(cell.value==v for cell in d.projection.grid[k])}
    if not missing:
        return 1
    dialogue = q.policy.base.policy.dialogue
    fields = dialogue.sources
    ix = observe(prefix,dialogue.interpreter.context(prefix)[0],d,q.policy.base.evidence.origin)
    level = 1
    for k,v in missing.items():
        spec = fields.fields[a.service][k]
        default = fields.defaults[(a.service,a.method)].get(k)
        mask = match(*ix,k,spec,default)(v)
        level = max(level, 2 if mask & LITERAL else 3 if mask & FINITE else 4)
    return level


@torch.inference_mode()
def inspect(uid):
    path = c.records[uid]
    prefix = []
    first = ask = draft = req_mask = draft_mask = 0
    last = None
    for j,step in enumerate(path):
        text = c.p.ds[uid][2*j][0]
        prefix.append((text,c.p.syntax[text],None))
        opts = transitions(q.policy,prefix)
        if step.kind == Kind.REQUEST:
            v = request_cost(opts,step,examples[uid][j])
            ask = max(ask,v)
            req_mask |= 1<<v
            if not first and v:
                first = 2 if step.examples else 1
        elif step.kind == Kind.CONFIRM:
            v = cost(opts,prefix,step,last)
            draft = max(draft,v)
            draft_mask |= 1<<v
            if not first and v:
                first = 3
        else:
            assert step.kind == Kind.OPERATION and j == len(path)-1
            v = cost(opts,prefix,step,last)
            if not first and v:
                first = 4
            method = c.p.ds[uid][2*j+1][1][0]
            return uid,first,ask,draft,v,int(q.methods[method].transactional),int(method[0] in c.unseen),req_mask,draft_mask
        prefix.append(('',None,None))
        last = step.action
    raise ValueError('no terminal')


def report(rows, previous):
    logged = {}
    for uid,g in groupby(previous,key=lambda r:r['dialogue']):
        end = list(g)[-1]
        if end['depth']>=3:
            logged[uid] = 0 if end['target'] else (2 if end['examples'] else (0,1,3,4)[end['kind']])
    assert list(logged) == [r['dialogue'] for r in rows]
    for r in rows:
        assert logged[r['dialogue']] == r['first'], (r,logged[r['dialogue']])
        assert bool(r['first']) == bool(r['request'] or r['draft'] or r['terminal'])
    def count(group):
        grid = [[sum(r['request']<=i and max(r['draft'],r['terminal'])<=j for r in group)
                 for j in range(4)] for i in range(4)]
        return dict(n=len(group),reachable=grid,
                    offered_terminal=sum(r['terminal']==0 for r in group),
                    offered_after_request_fix=sum(r['terminal']==r['draft']==0 for r in group),
                    offered_after_draft_fix=sum(r['terminal']==r['request']==0 for r in group),
                    terminal=Counter(BIND[r['terminal']] for r in group))
    return dict(all=count(rows), first={label:count([r for r in rows if r['first']==i])
                  for i,label in enumerate(FAIL)}, by_type={label:count([r for r in rows if r[k]==b])
                  for label,k,b in (('read','transaction',0),('transaction','transaction',1),('unseen','unseen',1))})


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    verify = parser.parse_args().verify
    torch.set_num_threads(1)
    path = HERE/'route_supply.json'
    result = dict(protocol=PLAN, design=q.sha((HERE/'route_supply.md').read_bytes()),
                  first=FAIL,request=ASK,bindings=BIND)
    if not verify:
        known = {hint for _,seq in requests('train') for group in seq for hint in group}
    for split in ('dev','test'):
        ref = q.load(HERE/'results.json')[split]
        prev = rows_from('matched-interventions-'+split, ref['manifest'], HEADER)
        tag = 'route-supply-'+split
        if verify:
            digest = q.load(path)[split]['manifest']
        else:
            c.init(split)
            public = {(s['service_name'],f['name']):set(f['possible_values'])
                      for s in q.source(split)[0] for f in s['slots']}
            examples = dict(requests(split))
            long = [uid for uid in c.p.ds if len(c.records[uid])>=3]
            with get_context('fork').Pool(14) as pool:
                data = pool.map(inspect,long,chunksize=6)
            report([dict(zip(COLS,r,strict=True)) for r in data],prev)
            digest = publish('toolVSS/'+tag+'-v1',COLS,data)
        rows = rows_from(tag,digest,COLS)
        stats = report(rows,prev)
        result[split] = dict(stats,manifest=digest)
        print(split,stats['all'],flush=True)
        for k,g in stats['first'].items():
            print(k,g['n'],g['offered_terminal'],g['reachable'][2],flush=True)
    if verify:
        assert json.loads(json.dumps(result))==q.load(path)
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
