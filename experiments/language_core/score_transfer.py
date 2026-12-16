"""Score the exploratory date-role transfer and reversal against the same controls."""
import argparse,json
from score_core import PLAN,score,changes,NEW,SCHEMA,publish,rows_from,HEAD,q,HERE,PARENT


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify = cli.parse_args().verify
    path = HERE/'transfer.json'
    ref = q.load(HERE/'direction-frozen.json')
    assert ref['learned']==q.sha((HERE/'direction.json').read_bytes())
    assert q.load(HERE/'direction.json')['design']==q.sha((HERE/'transfer.md').read_bytes())
    arms = {'full':{s:q.load(HERE/'frozen.json')[s]['full'] for s in ('dev','test')}}
    for k in ('transferred','reversed'):
        arms[k] = {s:ref[s][k] for s in ('dev','test')}
    report = dict(protocol=PLAN,arms=list(arms))
    for split in ('dev','test'):
        previous = q.load(PARENT/'results.json')[split]
        prior = rows_from('joint-transition-'+split,previous['manifest'],HEAD)
        diff = 'language-direction-'+split
        if verify:
            digest = q.load(path)[split]['manifest']
        else:
            raw,_ = changes(split,prior,arms)
            digest = publish('toolVSS/'+diff+'-v1',SCHEMA,raw)
        new = rows_from('language-core-services-'+split,q.load(HERE/'results.json')[split]['manifests'][1],NEW)
        rows = rows_from(diff,digest,SCHEMA)
        report[split] = dict(score(split,prior,arms,rows,new),manifest=digest)
        print(split,report[split]['variants'])
    if verify:
        assert report==q.load(path)
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
