"""Separate having a correct goal projection from the route choices offered and taken."""
import argparse
from collections import Counter
from itertools import groupby
import json

from assess_outlook import ARMS, c, q, HERE, KEYS, RESULT, HEADER, rows_from, action_type, paired


def diagnosis(split):
    summary = q.load(RESULT)[split]
    rows = rows_from('remaining-questions-'+split,summary['manifest'],KEYS)
    prior = q.load(c.HERE/'results.json')[split]
    ref = rows_from('matched-interventions-'+split,prior['manifest'],HEADER)
    reason,slots,cost = Counter(),Counter(),Counter()
    delta, long, supporting = [],[],[]
    for uid,it in groupby(zip(rows,ref,strict=True),key=lambda p:p[0]['dialogue']):
        path = list(it)
        x,r = path[0]
        assert uid==r['dialogue']
        goal = x['destination']>0 and x['predicted']==x['destination']
        matches = [goal and x['absent_later']==0 and x[a+'_fields']==x['later']
                   for a in ('immediate','remaining')]
        diff = int(matches[1])-int(matches[0])
        if x['absent_later'] or x['later']:
            delta.append(diff)
        if r['depth']<3:
            continue
        long.append(diff)
        if not matches[1]:
            continue
        available = bool(path[-1][1]['target'])
        ask = x['ask_remaining']
        expected = x['now']
        if r['target']>0 and r['target']==x['remaining']:
            category = 'matched'
        elif not r['target']:
            category = 'unavailable_opening'
        elif not ask:
            category = 'stopped' if not x['remaining'] else 'not_a_request'
        elif ask & x['later'] != ask:
            category = 'outside'
        elif not expected or x['absent_now']:
            category = 'other_kind'
        elif ask & expected==expected:
            category = 'strict_superset'
        elif ask & expected==ask:
            category = 'strict_subset'
        else:
            category = 'other_partition'
        reason[category] += 1
        if available:
            slots[category] += 1
        if available:
            correction = [a['remaining']==b['target'] for a,b in path]
            cost['with_first_supplied'] += int(all(correction[1:]))
            cost['with_interventions_supplied'] += int(correction[-1])
            cost['without_help'] += int(all(correction))
        else:
            f = path[-1][1]
            cost['missing_'+('operation' if f['kind']==3 else 'draft' if f['kind']==2
                             else 'examples' if f['examples'] else 'request')] += 1
        supporting.append(int(available))
    true = summary['forecast']['long']['remaining']
    assert sum(reason.values())==true['method_and_set'] and reason['matched']==true['then_first']
    assert cost['without_help']==true['then_complete']
    assert sum(slots.values())==sum(supporting)
    return dict(joint_gain_requested=paired(delta),joint_gain_long=paired(long),first=reason,
                first_when_route_available=slots,available=sum(supporting),controls=cost)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    output = HERE/'bottleneck.json'
    record = dict(source=q.sha(RESULT.read_bytes()))
    for split in ('dev','test'):
        record[split] = diagnosis(split)
        print(split,record[split])
    if verify:
        assert q.load(output)==record
    else:
        output.write_text(json.dumps(record,indent=2)+'\n')
