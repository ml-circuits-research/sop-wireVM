"""Re-execute all three arms and publish just the new attribution and decision columns."""
import json
import shutil
from fit_direction import BASE, OUT, HERE, PLAN, sha, SEEDS, SPLITS
from measure_effects import assess
from publish_effects import package, publish
from check_effects import check


def measure():
    report = json.loads((HERE/'results.json').read_bytes())
    frozen = json.loads((OUT/'frozen.json').read_bytes())
    assert frozen['protocol']==PLAN and frozen['fits']==sha((OUT/'fit.json').read_bytes())
    data = {}
    for split in SPLITS:
        raw = (OUT/(split+'.json')).read_bytes()
        assert sha(raw)==frozen[split]
        data[split] = json.loads(raw)
    results = {}
    for split in SPLITS:
        results[split] = assess(split,data[split],direction=True,directory=OUT)
        old = report['results'][split]
        ledger = json.loads((OUT/(split+'-ledger.json')).read_bytes())
        restored = [r[:9]+r[11:51] for r in ledger]
        assert sha(json.dumps(restored).encode())==old['ledger']
    shutil.copyfile(OUT/'fit.json',HERE/'direction-fit.json')
    (HERE/'direction-results.json').write_text(json.dumps(dict(seeds=SEEDS,hashes=frozen,results=results),indent=2)+'\n')
    return results


def export(results):
    fit = json.loads((HERE/'direction-fit.json').read_bytes())
    manifest = dict(archive=package(fit,OUT))
    raw = (OUT/'training.json').read_bytes()
    assert sha(raw)==fit['ledger']
    manifest['train'] = publish('toolVSS/request-direction-train-v1',
                                'dialogue turn index service question reused'.split(), json.loads(raw))
    for split in SPLITS:
        raw = (OUT/(split+'-ledger.json')).read_bytes()
        assert sha(raw)==results[split]['ledger']
        rows = [r[:3]+r[9:11]+r[51:] for r in json.loads(raw)]
        fields = 'dialogue turn service question reused'.split()
        fields += [f'direction_{i}_{kind}' for i in range(len(SEEDS))
                   for kind in ('fields','spoken','correct','subset')]
        manifest[split] = publish('toolVSS/request-direction-'+split+'-v1',fields,rows)
    (HERE/'direction-manifests.json').write_text(json.dumps(manifest,indent=2)+'\n')
    archive = OUT/'request-effects.npz'
    live = {s:check(s,archive,'direction',results[s],OUT) for s in SPLITS}
    (HERE/'direction-replay.json').write_text(json.dumps(live,indent=2)+'\n')


if __name__=='__main__':
    export(measure())
