"""Keep the paired outcomes available without shipping reader caches or proposal weights."""
import argparse
import json
from effect_score import q,DATA,HERE,rows_from,publish
from training_paths import side


FIELDS = ('turn','public','size','productive','gain','loss','harm','before','after')
HEAD = ('dialogue','fold')+FIELDS
TAG = 'ask-or-wait-train'


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--publish',action='store_true')
    args = cli.parse_args()
    ref = q.load(HERE/'train.json')
    path = HERE/'labels.json'
    if args.publish:
        blob = (DATA/'pairs.json').read_bytes()
        assert ref['sha256']==q.sha(blob)
        records = [(n,side(n),*(r[k] for k in FIELDS)) for n,r in json.loads(blob)]
        digest = publish('toolVSS/'+TAG+'-v1',HEAD,records)
    else:
        digest = q.load(path)['manifest']
    rows = rows_from(TAG,digest,HEAD)
    if args.publish:
        assert records==[tuple(r[k] for k in HEAD) for r in rows]
    assert len({r['dialogue'] for r in rows})==len(rows)==ref['opportunities']
    for r in rows:
        assert r['fold']==side(r['dialogue'])
        assert r['gain']-r['loss']==r['after']-r['before']
        assert r['after']<=r['productive'] and not (r['gain'] and r['loss'])
    assert {k:sum(r[k] for r in rows) for k in ref['totals']}==ref['totals']
    record = dict(manifest=digest,parent=ref['sha256'],rows=len(rows))
    if args.publish:
        path.write_text(json.dumps(record,indent=2)+'\n')
    else:
        assert q.load(path)==record
    print(record)
