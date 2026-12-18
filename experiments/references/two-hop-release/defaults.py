"""Post-selection review of development source coverage before changing a default."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

REF=Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def review(root,receipts):
    result={}
    for mode,receipt in receipts.items():
        oldname=receipt['previous']
        if mode=='toolVSS':
            baseline=read(REF/'release-decision.json')
            assert oldname==baseline['name'] and receipt['previous_sha256']==baseline['sha256']
            old=root/'seed-731'/oldname/str(baseline['epoch'])/'development.jsonl'
            assert sha256(old.read_bytes()).hexdigest()==baseline['trace']
        else:
            baseline=read(REF.parent/'turn-audit/results/wireVSS-dev.json')['inputs']
            assert receipt['previous_sha256']==baseline['model']
            old=root/'wireVSS-own.jsonl'
        new=root/'seed-731'/receipt['name']/str(receipt['epoch'])/'development.jsonl'
        assert sha256(new.read_bytes()).hexdigest()==receipt['trace']
        by=defaultdict(lambda:dict(n=0,prior=0,candidate=0))
        signature=sha256()
        with old.open() as f,new.open() as g:
            for a,b in zip(map(json.loads,f),map(json.loads,g),strict=True):
                assert all(a[k]==b[k] for k in ('source','session','turn','text','domain'))
                a.pop('elapsed')
                signature.update(json.dumps(a,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
                s=by[a['source']]
                s['n']+=1
                s['prior']+=int(a['ok'])
                s['candidate']+=int(b['ok'])
        if mode=='wireVSS':
            assert signature.hexdigest()==baseline['own_without_elapsed_sha256']
        assert sum(x['n'] for x in by.values())==20604
        assert sum(x['prior'] for x in by.values())==receipt['decision']['previous']['all'][0]
        assert sum(x['candidate'] for x in by.values())==receipt['development'][0]
        lost=sorted(k for k,v in by.items() if v['prior'] and not v['candidate'])
        result[mode]=dict(split='dev',complete_losses=lost,prior=oldname,by_source=by,
                          default=oldname if lost else receipt['name'])
    return result


def set_defaults(site,original,receipts,review,ui):
    """Preserve both selected candidates for comparison even if a default stays."""
    docs=site/'docs'
    manifest=docs/'build/manifest.mjs'
    compare=docs/'model-comparison/manifest.json'
    catalog=read(compare)
    prefix='export default '
    main=json.loads(manifest.read_text().removeprefix(prefix))
    old=json.loads((original/'docs/build/manifest.mjs').read_text().removeprefix(prefix))
    previous=main['release']
    for mode,row in review.items():
        if row['complete_losses']:
            main['active'][mode]=old['active'][mode]
            catalog['main'][mode]=row['prior']
        assert catalog['main'][mode]==main['active'][mode]['name']==row['default']
    version=sha256(json.dumps([previous,ui,catalog['main']],sort_keys=True).encode()).hexdigest()[:16]
    main['release']=version
    manifest.write_text(prefix+json.dumps(main,indent=2,ensure_ascii=False)+'\n')
    compare.write_text(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n')
    for file in ('index.html','settings.html','settings.mjs','chat.mjs','session.mjs','worker.mjs',
                 'model-comparison/index.html','model-comparison/app.mjs','model-comparison/loader.mjs',
                 'model-comparison/worker.mjs','model-comparison/studio.mjs'):
        path=docs/file
        path.write_text(path.read_text().replace('?v='+previous,'?v='+version))
    return version
