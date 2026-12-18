"""Compare both final candidates with the models installed before their release."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from measure import R, digest, paired, read, save


def compare(mode, previous, oldtrace):
    spec=json.loads((HERE/'verified.json').read_text())['promotions'][mode]
    a=R/'demo-stage'/(oldtrace+'.jsonl')
    b=R/'final-731'/('twice-'+mode+'-test.jsonl')
    assert spec['previous']==previous
    for path,weights in ((a,spec['previous_sha256']),(b,spec['sha256'])):
        meta=json.loads(path.with_suffix('.json').read_text())
        assert meta['archive']==weights and meta['trace']==digest(path) and meta['split']=='test'
    out=paired(a,b,'test')
    out.update(prior=previous,candidate=spec['name'],prior_sha256=spec['previous_sha256'],
               candidate_sha256=spec['sha256'])
    changes=defaultdict(Counter)
    for x,y in zip(read(a,'test'),read(b,'test'),strict=True):
        if x['domain']!='dialog':
            continue
        assert x['gold_calls']==y['gold_calls']
        scope=('different' if x['altered'] else 'matching')+' to '+('different' if y['altered'] else 'matching')
        for label in ('entry '+scope,'first reference '+x['gold_calls'][0]['type'],'source '+x['source']):
            changes[label].update(n=1,prior=int(x['ok']),candidate=int(y['ok']),
              wins=int(y['ok'] and not x['ok']),losses=int(x['ok'] and not y['ok']))
    for prefix in ('entry ','first reference ','source '):
        c=sum((v for k,v in changes.items() if k.startswith(prefix)),Counter())
        assert c['n']==out['groups']['dialog']['total']==14013
        for k in ('wins','losses'):
            assert c[k]==out['groups']['dialog'][k]
    out['dialogue_by_entry_operation_and_source']=dict(sorted(changes.items()))
    return out


if __name__=='__main__':
    report={m:compare(m,n,t) for m,n,t in [('wireVSS','typed-wireVSS','typed-wireVSS'),
                                          ('toolVSS','linked-toolVSS','linked-seven')]}
    save(HERE/'versus-installed.json',report)
    for key,record in report.items():
        for domain in ('draw','dialog'):
            print(key,domain,record['groups'][domain])
