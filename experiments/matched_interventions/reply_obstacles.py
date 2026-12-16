"""Post hoc decomposition of first discrepancies on reachable, longer routes."""
import argparse
from collections import Counter
from itertools import groupby
import json

from score_replies import COLUMNS, DEST, rows_from, ARMS, HERE, q
from ordering import CATEGORIES, COLUMNS as BEFORE


def explain(rows,openings,stats):
    failures = {a:Counter() for a in ARMS}
    missed = {a:Counter() for a in ARMS}
    supplied = {a:Counter() for a in ARMS}
    for uid,items in groupby(rows,key=lambda r:r['dialogue']):
        path = list(items)
        depth = path[0]['depth']
        if depth<3:
            continue
        for a in ARMS:
            if len(path)!=depth or not all(r[a+'_target']>0 for r in path):
                continue
            correct = [r[a+'_target']==r[a+'_index'] for r in path]
            if all(correct):
                failures[a]['complete'] += 1
            else:
                i = correct.index(False)
                stage = 'opening' if i==0 else 'terminal' if i+1==depth else 'intermediate'
                failures[a][stage] += 1
                if i==0:
                    missed[a][openings[uid]] += 1
            supplied[a]['opening'] += int(all(correct[1:]))
            supplied[a]['interventions'] += int(correct[-1])
            supplied[a]['operation'] += int(all(correct[:-1]))
    for i,a in enumerate(ARMS):
        assert sum(failures[a].values())==stats['offered_two_or_more']['totals'][i]
        assert failures[a]['complete']==stats['two_or_more']['totals'][i]
        assert sum(missed[a].values())==failures[a]['opening']
    return dict(first_discrepancy=failures,opening_category=missed,correct_if_supplied=supplied)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    check = parser.parse_args().verify
    path = HERE/'reply-obstacles.json'
    report = dict(source=q.sha(DEST.read_bytes()))
    for split in ('dev','test'):
        stats = q.load(DEST)[split]
        rows = rows_from('reply-binding-'+split,stats['manifest'],COLUMNS)
        order = rows_from('intervention-order-'+split,q.load(HERE/'ordering.json')[split]['manifest'],BEFORE)
        first = {r['dialogue']:CATEGORIES[r['memory']] for r in order}
        found = explain(rows,first,stats)
        prior = q.load(HERE/'prefix_control.json')[split]
        assert found['correct_if_supplied']['prior']['opening']==prior['given_first']
        report[split] = found
        print(split,{k:v['addressed'] for k,v in found.items()})
    if check:
        assert q.load(path)==report
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
