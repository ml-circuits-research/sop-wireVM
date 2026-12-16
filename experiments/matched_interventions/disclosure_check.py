"""Private check for separately addressable natural-language literals. No policy training."""
import argparse
from collections import Counter
import json
from multiprocessing import get_context
from dataclasses import dataclass

import torch
import collect_actions as c
from archive import HERE,PLAN,files
from ordering import COLUMNS as ORDER,CATEGORIES
from score_actions import HEADER,rows_from,publish,q
from wirevm.tools.intervention import Kind
from wirevm.tools.joint_transition import transitions
from wirevm.tools.result_focus import speech,surface,covers

KEYS=('dialogue','requested','available','sources','destination','before','after','unchanged','removed')
ABSENT,INCOMPLETE,WRONG,EXACT = range(4)


@dataclass(frozen=True)
class Witness:
    role: str
    value: str
    source: int


def acts(turn):
    return [(f['service'],a) for f in turn['frames'] for a in f['actions']]


def evidence(turns,syntax):
    # No service call or payload is inspected here. Input ends at the last user turn.
    seen = Counter()
    records = {}
    blocked = False
    for i in range(0,len(turns),2):
        reply = turns[i]
        user = acts(reply)
        seen.update((s,a['slot']) for s,a in user if a['act']=='INFORM')
        if i==0:
            continue
        prompt = acts(turns[i-1])
        blocked |= any(a['act']=='CONFIRM' for _,a in prompt)
        if blocked or not prompt or any(a['act']!='REQUEST' or a['values'] or
                                        a.get('canonical_values') for _,a in prompt):
            continue
        if not user or any(a['act']!='INFORM' for _,a in user):
            continue
        allowed = {(s,a['slot']) for s,a in prompt}
        text = ' '.join(reply['utterance'].split())
        terms = speech(text,syntax[text])
        for service,a in user:
            key = (service,a['slot'])
            if key not in allowed or len(a['values'])!=1 or a['values']!=a.get('canonical_values'):
                continue
            literal, = a['values']
            if literal and literal in text and covers(terms,surface(literal)):
                records[key] = Witness(key[1],literal,i)
    return {k:v for k,v in records.items() if seen[k]==1}


def ledger(split,eligible):
    out = {}
    for _,name,ds in files((split,)):
        if name=='schema.json':
            continue
        for row in ds:
            uid = row['dialogue_id']
            if uid in eligible:
                # The checker knows only the segment boundary and the earlier dialogue.
                end = 2*eligible[uid]['depth']-1
                out[uid] = evidence(row['turns'][:end],c.p.syntax)
    assert set(out)==set(eligible)
    return out


def assess(uid):
    text = c.p.ds[uid][0][0]
    msg = (text,c.p.syntax[text])
    action = c.position(uid,[msg],[]).choices[openings[uid]['memory']]
    assert action.kind==Kind.REQUEST
    records = banks[uid]
    got = [records[(action.service,k)] for k in action.fields if (action.service,k) in records]
    options = transitions(q.policy,[(text,msg[1],None)])
    choices = [d for d in options.decisions if d.projection.contract.service==action.service
               and not d.projection.contract.transactional
               and set(action.fields)<=set(d.projection.grid)]
    fixed,removal = 0,0
    before = after = None
    if len(choices)==1:
        d, = choices
        contract = d.projection.contract
        def assemble(items):
            v = dict(d.values)
            for item in items:
                if item.role in v and v[item.role]!=item.value:
                    return None
                v[item.role] = item.value
            return (contract.name,v) if set(contract.required)<=v.keys() else None
        before = assemble([])
        def answer(items):
            if {w.role for w in items}!=set(action.fields):
                return None
            return assemble(items)
        after = answer(got)
        if len(got)==len(action.fields):
            assert after==answer(got[::-1])
            fixed = 1
            for w in got:
                assert answer([v for v in got if v.source!=w.source]) is None
            removal = 1
    # Grading begins here.
    required = c.p.ds[uid][2*openings[uid]['depth']-1][1][:2]
    def verdict(v):
        if len(choices)!=1:
            return ABSENT
        return INCOMPLETE if v is None else EXACT if v==required else WRONG
    return (uid,len(action.fields),len(got),len({v.source for v in got}),len(choices),
            verdict(before),verdict(after),fixed,removal)


def summary(rows):
    out = Counter()
    assert list(openings)==[r['dialogue'] for r in rows]
    for r in rows:
        full = r['requested']==r['available']
        assert 0<=r['sources']<=r['available']<=r['requested']
        assert r['removed']==r['unchanged']==int(full and r['destination']==1)
        out['episodes'] += 1
        out['full_evidence'] += full
        out['multiple_sources'] += full and r['sources']>1
        out['unique_contract'] += r['destination']==1
        out['comparable'] += r['removed']
        if not r['removed']:
            assert r['after'] not in (WRONG,EXACT)
            continue
        for k in ('before','after'):
            for i,label in enumerate(('absent','unresolved','wrong','exact')):
                out[k+'_'+label] += r[k]==i
        out['gained'] += r['before']!=EXACT and r['after']==EXACT
        out['lost'] += r['before']==EXACT and r['after']!=EXACT
        out['multiple_exact'] += r['after']==EXACT and r['sources']>1
    return out


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    torch.set_num_threads(1)
    path = HERE/'evidence.json'
    result = dict(protocol=PLAN,design=q.sha((HERE/'evidence.md').read_bytes()))
    for split in ('dev','test'):
        order = rows_from('intervention-order-'+split,q.load(HERE/'ordering.json')[split]['manifest'],ORDER)
        accepted = {r['dialogue'] for r in order if CATEGORIES[r['memory']]=='includes_later'}
        source = rows_from('matched-interventions-'+split,q.load(HERE/'results.json')[split]['manifest'],HEADER)
        openings = {r['dialogue']:r for r in source if r['turn']==0 and r['dialogue'] in accepted}
        assert set(openings)==accepted
        tag = 'intervention-evidence-'+split
        if check:
            digest = q.load(path)[split]['manifest']
        else:
            c.init(split)
            banks = ledger(split,openings)
            with get_context('fork').Pool(12) as pool:
                raw = pool.map(assess,openings,chunksize=5)
            summary([dict(zip(KEYS,r,strict=True)) for r in raw])
            digest=publish('toolVSS/'+tag+'-v1',KEYS,raw)
        result[split]=dict(summary(rows_from(tag,digest,KEYS)),manifest=digest)
        print(split,result[split],flush=True)
    if check:
        assert q.load(path)==result
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
