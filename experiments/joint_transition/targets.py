"""Export compact supervision and proposal availability without dialogue text or dense caches."""
import argparse
import json
from collections import Counter

from experiments.e37_planning.export import publish
from frame_score import rows_from
from pack_transitions import HERE,arrays,side,q


HEAD = ('dialogue','turn','fold','options','complete_mask','target')
TAG = 'joint-transition-train'


def records():
    data,rows = arrays('train')
    features = data['features']
    lo = 0
    for uid,sequence in rows:
        for j,target in enumerate(sequence):
            start,end = data['steps'][lo:lo+2]
            count = int(end-start)
            complete = features[start:end,0]
            mask = sum(int(w)<<k for k,w in enumerate(complete))
            yield uid,2*j,side(uid),count,mask,target
            lo += 1
    assert lo==len(data['steps'])-1


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--publish',action='store_true')
    args = cli.parse_args()
    path = HERE/'targets.json'
    if args.publish:
        raw = list(records())
        digest = publish('toolVSS/'+TAG+'-v1',HEAD,raw)
    else:
        digest = q.load(path)['manifest']
    examples = rows_from(TAG,digest,HEAD)
    if args.publish:
        assert raw==[tuple(r[k] for k in HEAD) for r in examples]
    counts = Counter()
    decisions = Counter()
    for r in examples:
        n = r['dialogue']
        assert side(n)==r['fold'] and r['turn']==2*counts[n]
        counts[n] += 1
        k,mask = r['target'],r['complete_mask']
        assert 0<=mask<(1<<r['options'])
        assert k in (0,1) or (k>=2 and mask & 1<<(k-2))
        decisions['wait' if k==0 else 'missing' if k==1 else 'available'] += 1
    ref = q.load(HERE/'train.json')
    assert len(counts)==ref['dialogues'] and len(examples)==ref['turns']
    assert sum(r['options'] for r in examples)==ref['candidates']
    result = dict(manifest=digest,parent=ref['rows']['sha256'],dialogues=len(counts),labels=decisions)
    if args.publish:
        path.write_text(json.dumps(result,indent=2)+'\n')
    else:
        assert result==q.load(path)
    print(result)
