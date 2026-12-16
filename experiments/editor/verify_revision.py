"""Independent checks on the two repositories after packing. Re-execute both versions in the current VM."""
from shared import *
from freeze import validate
from wirevm.tools.editor_scene import BOOK
from wirevm.tools.editor_policy import OPS


def verify():
    if not V2:raise RuntimeError('set WIREVM_EDITOR_VERSION=2')
    spec=specification()
    assert digest((HERE/'dataset.json').read_text())==spec['base']['sha256']
    for d in ['public',*spec['manifests']]:
        module=(spec['base']['space'] if d in spec['base']['domains'] else SPACE)+'/'+d
        assert gzip.decompress((DATA/module/'manifest.csv.gz').read_bytes())==(Path('dataset')/module/'manifest.csv').read_bytes()
    cases=[]
    seen={}
    counts=Counter()
    details=Counter()
    sessions=set()
    for ep in episodes(('train','dev','test')):
        cases.append(ep)
        r=ep[0]
        key=(r['source'],r['session'])
        assert key not in sessions
        sessions.add(key)
        counts[r['split']+'.sessions']+=1
        if r['split']=='train':
            details['six_or_longer']+=len(ep)>=6
        for r in ep:
            counts[r['split']+'.turns']+=1
            text=normalized(r['text'])
            assert seen.setdefault(text,r['split'])==r['split']
            if r['split']=='train':
                calls=parse(r['calls'])
                details['signed_requests']+=bool(re.search(r'(?<!\w)-\d+',r['text']))
                details['multiple']+=len(calls)>1
                details['arrows_to_choose']+=r['state'].count(' draw.edge ')>=2 and any(
                    w.type=='tool.draw-bend' or w.get('edge') or w.type=='tool.draw-set' for w in calls)
                details['calls']+=len(calls)
    assert counts==spec['counts'] and Counter(seen.values())==spec['distinct']
    out=dict(dataset=fingerprint(),counts=counts,training=details)
    print(out,flush=True)
    out['replayed']=validate(cases)
    assert out['replayed']==spec['replayed']
    (SPEC.parent/'verified.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':verify()
