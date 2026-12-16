"""Paired training and frozen predictions. Evaluation runs in a separate process."""
import json
import sys

import automatic as a
from echo import prepare

OUT = a.PATH/'paired'
ARMS = ('combined', 'boolean')
SEEDS = tuple(range(a.SEED, a.SEED+5))
SPLITS = ('dev', 'test')


def train():
    x, base, echo, words, ref, report = prepare(boolean=True)
    assert report['targets'] == '0204894a0c8ae5a88866a86b1e8734df44aab0ccd4f1438104237078d37e50f2'
    cases = {}
    for seed in SEEDS:
        pair = {}
        for arm, y in zip(ARMS, (base, echo), strict=True):
            fit = a.fit(f'{arm}-{seed}', x, y, words, seed=seed)
            pair[arm] = fit
        assert pair['combined']['start'] == pair['boolean']['start']
        if seed == a.SEED:
            assert pair['combined'] == ref['combined']
            assert pair['boolean']['sha256'] == '5f93bfda27eeb51624ffa8461b09bbdc033b1797ca049307bd6bc90b6718304c'
        cases[seed] = pair
    report['fits'] = cases
    report['plan'] = a.sha((a.ROOT/'repeats.md').read_bytes())
    (OUT/'fit.json').write_text(json.dumps(report, indent=2)+'\n')


def predict():
    report = json.loads((OUT/'fit.json').read_text())
    protocol = a.sha((a.ROOT/'repeats.md').read_bytes())
    assert report['plan'] == protocol
    checks = {'plan': protocol}
    for split in SPLITS:
        data, replies, syntax = a.read(split)
        support = a.orient(data, replies, syntax, 0)
        data['rows'] = [r for r in data['rows'] if a.half(r)]
        keys = list(map(a.key, data['rows']))
        assert not set(keys).intersection(replies)
        batch = None
        decisions = {}
        for seed in SEEDS:
            pair = {}
            for arm in ARMS:
                vocab, net = a.load(f'{arm}-{seed}', report['fits'][str(seed)][arm])
                if batch is None:
                    words = vocab
                    batch = a.batch(data, syntax, [support], words)
                assert vocab == words
                pair[arm] = a.infer(arm, net, batch, data)
            decisions[seed] = pair
        raw = json.dumps(dict(keys=keys, decisions=decisions), separators=(',', ':')).encode()
        (OUT/(split+'.json')).write_bytes(raw)
        checks[split] = a.sha(raw)
        print(split, checks[split], flush=True)
    (OUT/'frozen.json').write_text(json.dumps(checks, indent=2)+'\n')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    if sys.argv[1:] == ['train']:
        train()
    elif not sys.argv[1:]:
        predict()
    else:
        raise ValueError('expected train or no arguments')
