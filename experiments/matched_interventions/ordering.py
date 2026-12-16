"""Retrospective location of first discrepancies. Never return a user message."""
from collections import Counter
from multiprocessing import get_context
import argparse
import json
import torch

import collect_actions as c
from score_actions import HEADER,rows_from,publish
from freeze_actions import HERE,PLAN,q,ARMS
from wirevm.tools.intervention import Kind

CATEGORIES = ('exact','stopped','operation','wrong_service','different_kind','draft',
              'same_fields','subset_first','includes_later','extra_fields','disjoint')
COLUMNS = ('dialogue',*ARMS)


def classify(choice,steps):
    first = steps[0]
    if first.action and not first.examples and choice==first.action:
        return 'exact'
    if choice.kind==Kind.STOP:
        return 'stopped'
    if choice.kind==Kind.OPERATION:
        return 'operation'
    service = steps[-1].action.service if steps[-1].action else None
    if first.action:
        service = first.action.service
    if service and choice.service!=service:
        return 'wrong_service'
    if choice.kind!=first.kind:
        return 'different_kind'
    if choice.kind==Kind.CONFIRM:
        return 'draft'
    keys = set(choice.fields)
    current = set(first.action.fields) if first.action else set()
    union = {k for step in steps if step.kind==Kind.REQUEST and step.action
             and step.action.service==choice.service for k in step.action.fields}
    if keys==current:
        return 'same_fields'
    if keys<current:
        return 'subset_first'
    if keys<=union:
        return 'includes_later'
    return 'extra_fields' if keys&union else 'disjoint'


def inspect(row):
    uid = row['dialogue']
    text = c.p.ds[uid][0][0]
    menu = c.position(uid,[(text,c.p.syntax[text])],[])
    assert row['size']==len(menu.choices)
    labels = [classify(menu.choices[row[arm]],c.records[uid]) for arm in ARMS]
    return uid,*(CATEGORIES.index(k) for k in labels)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    verify=parser.parse_args().verify
    path=HERE/'ordering.json'
    source=q.load(HERE/'results.json')
    out = dict(protocol=PLAN,design=q.sha((HERE/'ordering.md').read_bytes()),categories=CATEGORIES)
    torch.set_num_threads(1)
    for split in ('dev','test'):
        rows = rows_from('matched-interventions-'+split,source[split]['manifest'],HEADER)
        long = [r for r in rows if r['turn']==0 and r['depth']>=3]
        tag = 'intervention-order-'+split
        if verify:
            digest = q.load(path)[split]['manifest']
        else:
            c.init(split)
            with get_context('fork').Pool(14) as pool:
                data = pool.map(inspect,long,chunksize=6)
            digest = publish('toolVSS/'+tag+'-v1',COLUMNS,data)
        info = rows_from(tag,digest,COLUMNS)
        counts = {a:Counter() for a in ARMS}
        for r,s in zip(long,info,strict=True):
            assert r['dialogue']==s['dialogue']
            for a in ARMS:
                k=CATEGORIES[s[a]]
                assert (k=='exact')==(r['target']>0 and r['target']==r[a])
                counts[a][k]+=1
        assert [v['exact'] for v in counts.values()]==source[split]['earned_first_on_long']['totals']
        out[split]=dict(counts,manifest=digest)
        print(split,counts['memory'],flush=True)
    if verify:
        assert json.loads(json.dumps(out))==q.load(path)
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')
