"""Publish integer supervision, with explicit unknown labels for absent values."""
import argparse
from collections import Counter
import json
from itertools import groupby

from collect import HERE,STORE,load_training,q,side
from transition_scores import publish,rows_from

NAME = 'assignment-space-train'
HEAD = ('dialogue','turn','fold','role','options','sources','target')


def raw_targets(info):
    data = load_training()
    blob = (STORE/'locations.json').read_bytes()
    assert q.sha(blob)==info['locations']
    offset = 0
    for (uid,t),(roles,anchors,_) in zip(json.loads(blob),data['turns'],strict=True):
        for j in range(roles):
            yield uid,t,side(uid),j,int(data['sizes'][offset]),int(anchors),int(data['targets'][offset])
            offset += 1
    assert offset==info['roles']


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--publish',action='store_true')
    make = cli.parse_args().publish
    info = q.load(HERE/'training.json')
    path = HERE/'targets.json'
    if make:
        labels = list(raw_targets(info))
        digest = publish('toolVSS/'+NAME+'-v1',HEAD,labels)
    else:
        digest = q.load(path)['manifest']
    rows = rows_from(NAME,digest,HEAD)
    if make:
        assert labels==[tuple(r[k] for k in HEAD) for r in rows]
    assert len(rows)==info['roles'] and sum(r['options'] for r in rows)==info['rows']
    hist = Counter()
    for _,group in groupby(rows,lambda r:(r['dialogue'],r['turn'])):
        missed = 0
        for j,r in enumerate(group):
            assert j==r['role'] and -1<=r['target']<r['options'] and r['sources']>0
            assert r['fold']==side(r['dialogue'])
            missed += r['target']<0
        hist[missed] += 1
    assert sum(hist.values())==info['calls'] and sum(k*v for k,v in hist.items())==info['unavailable']
    report = dict(manifest=digest,training=q.sha((HERE/'training.json').read_bytes()),
                  calls_by_missing_count={str(k):v for k,v in sorted(hist.items())})
    if make:
        path.write_text(json.dumps(report,indent=2)+'\n')
    else:
        assert q.load(path)==report
    print(report)
