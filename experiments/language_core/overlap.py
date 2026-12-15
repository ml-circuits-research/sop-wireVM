"""Intersection with the retained complete trajectories, checked against the original ledger."""
import argparse,json
from collections import Counter
from itertools import groupby
from hidden import q,STORE,COLUMNS,HERE,PARENT,rows_from,HEAD,publish


def summary(split,rows):
    prior = q.load(PARENT/'results.json')[split]
    steps = rows_from('joint-transition-'+split,prior['manifest'],HEAD)
    joint = Counter()
    failure = Counter()
    retained = Counter()
    for (n,series),r in zip(groupby(steps,lambda a:a['dialogue']),rows,strict=True):
        assert n==r['dialogue']
        turns = list(series)
        def correct(s):
            i,y = s['scores_index'],s['target']
            return (i>=2 and i==y) if y else i<2
        old = all(map(correct,turns))
        new = not r['stop']
        assert r['user_steps']<=len(turns)
        if new:
            assert r['matched']==sum(s['target']!=0 for s in turns) and r['user_steps']==len(turns)
        joint[['neither','new_only','old_only','both'][2*old+new]] += 1
        if old and not new:
            failure[['complete','missing','extra','method','arguments'][r['stop']]] += 1
        if old:
            group = 'multiple' if sum(s['target']!=0 for s in turns)>1 else 'single'
            retained[group] += 1
            retained[group+'_surviving'] += int(new)
    assert joint['both']+joint['old_only']==prior['complete']['totals'][1]
    return dict(overlap=joint,lost_at=failure,old=retained,correct_reached=sum(s['matched'] for s in rows),
                first_wrong=sum(r['stop']>=2 for r in rows),first_transaction=sum(r['transaction'] for r in rows))


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    path = HERE/'hidden.json'
    report = {}
    for split in ('dev','test'):
        k = 'hidden-system-'+split
        if verify:
            digest = q.load(path)[split]['manifest']
        else:
            raw = q.load(STORE/(split+'-hidden.json'))
            digest = publish('toolVSS/'+k+'-v1',COLUMNS,raw)
        rows = rows_from(k,digest,COLUMNS)
        if not verify:
            assert raw==[[a[key] for key in COLUMNS] for a in rows]
        report[split] = dict(summary(split,rows),manifest=digest)
        print(split,report[split])
    if verify:
        assert report==q.load(path)
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
