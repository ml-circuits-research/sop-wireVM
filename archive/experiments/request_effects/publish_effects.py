"""Build the first fit only and publish automatic target deltas and frozen replays."""
import json
import numpy as np
from fit_effects import ROOT, OUT, HERE, SEEDS, SPLITS, sha
from experiments.e37_planning.export import publish


def package(report, directory=OUT):
    previous = ROOT.parents[1]/'models/toolVSS/linked.npz'
    assert sha(previous.read_bytes())==json.loads((ROOT/'linked-live.json').read_text())['sha256']
    weights = directory/f'linked-{SEEDS[0]}.npz'
    assert sha(weights.read_bytes())==report['fits'][str(SEEDS[0])]['sha256']
    archive = directory/'request-effects.npz'
    with np.load(previous,allow_pickle=False) as old, np.load(weights,allow_pickle=False) as net:
        np.savez_compressed(archive, **dict(net),vocabulary=old['vocabulary'])
    return dict(sha256=sha(archive.read_bytes()),bytes=archive.stat().st_size)


def run():
    report = json.loads((HERE/'results.json').read_bytes())
    fit = json.loads((HERE/'fit.json').read_bytes())
    assert sha((HERE/'fit.json').read_bytes())==report['hashes']['fits']
    manifests = dict(archive=package(fit))
    for split in ('train',*SPLITS):
        if split=='train':
            raw = (OUT/'training.json').read_bytes()
            assert sha(raw)==fit['ledger']
            header = 'dialogue turn index service added kinds'.split()
        else:
            raw = (OUT/(split+'-ledger.json')).read_bytes()
            assert sha(raw)==report['results'][split]['ledger']
            header = 'dialogue turn service target old_teacher added new_schema typed supplied_correct'.split()
            header += [f'{arm}_{i}_{kind}' for arm in ('prior','equivalent') for i in range(len(SEEDS))
                       for kind in ('fields','spoken','correct','subset')]
        rows = json.loads(raw)
        digest = publish('toolVSS/request-effects-'+split+'-v1',header,rows)
        manifests[split] = dict(records=len(rows),manifest=digest)
    (HERE/'manifests.json').write_text(json.dumps(manifests,indent=2)+'\n')
    print(manifests)


if __name__=='__main__':
    run()
