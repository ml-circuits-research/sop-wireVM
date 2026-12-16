"""Cross the trained selector and binder with both readers before scoring."""
import json
import numpy as np

from prefixes import HERE, OUT, SEEDS, SPLITS, sha
from learn import arrays, restore, predict
from outcomes import frozen


TRAINING = ('rvss', 'direct')
PATHS = dict(rvss=OUT, direct=OUT/'direct')


def compare():
    original = frozen()
    reference = json.loads((HERE/'frozen.json').read_text())
    direct = json.loads((PATHS['direct']/'trajectory-fit.json').read_text())
    fits = {'rvss': reference['fits']['trajectory'], 'direct': direct}
    base = fits['rvss']['train']
    assert direct['train']['keys'] == base['keys']
    assert direct['train']['reader'] == 'spacy-direct-en_core_web_lg'
    assert all(fits['rvss']['fits'][str(s)]['initial'] == direct['fits'][str(s)]['initial'] for s in SEEDS)
    typed = json.loads((PATHS['direct']/'framed.json').read_text())
    assert typed['train']['digest'] == direct['train']['digest']
    report = dict(protocol=sha((HERE/'readers.md').read_bytes()), training=direct, binder=typed,
                  timing=json.loads((OUT/'direct-time.json').read_text()), held={})
    for split in SPLITS[1:]:
        metadata = {}
        choices = {}
        for inference, folder in PATHS.items():
            data, info = arrays(split, folder=folder)
            assert info['keys'] == original[split]['keys']
            assert info['reader'] == fits[inference]['train']['reader']
            metadata[inference] = info
            for train in TRAINING:
                label = train+'_'+inference
                if label == 'rvss_rvss':
                    bindings = json.loads((HERE/'frame-bindings.json').read_text())['framed'][split]
                    source = OUT/(split+'-framed.json')
                else:
                    bindings = json.loads((PATHS[train]/('infer-'+inference+'.json')).read_text())[split]
                    source = PATHS[train]/(split+'-infer-'+inference+'.json')
                assert sha(source.read_bytes()) == bindings['sha256']
                assert bindings['keys'] == info['keys'] and bindings['inputs']['digest'] == info['digest']
                assert bindings['inputs']['reader'] == info['reader']
                metadata[label] = bindings['sha256']
                for seed in SEEDS:
                    net = restore({'trajectory': fits[train]}, 'trajectory', seed, data, folder=PATHS[train])
                    decisions = predict(net, data, 'trajectory')
                    if label == 'rvss_rvss':
                        with np.load(OUT/(split+'-frozen.npz')) as ref:
                            np.testing.assert_array_equal(decisions, ref[f'trajectory_{seed}'])
                    choices[label+'_'+str(seed)] = decisions
        file = OUT/(split+'-readers.npz')
        np.savez_compressed(file, **choices)
        metadata['choices'] = sha(file.read_bytes())
        report['held'][split] = metadata
    (HERE/'readers-frozen.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    compare()
