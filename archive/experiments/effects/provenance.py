"""Keep service result boundaries when attributing observed changes to questions."""
import json
import sys
from links import (ROOT, PATH, SEEDS, SPLITS, key, sha, infer, fit, prepare, vocabulary,
                   OUT as PREVIOUS)

OUT = PATH/'provenance'
PLAN = sha((ROOT/'provenance.md').read_bytes())


def train():
    vocab = vocabulary()
    tensors, labels, data, _ = prepare('train',vocab,isolate=True)
    report = dict(plan=PLAN, turns=len(data['rows']), targets=sha(labels.cpu().numpy().tobytes()),
                  active=int(labels.any(axis=1).sum()), positives=int(labels.sum()), fits={})
    control = json.loads((ROOT/'links-fit.json').read_text())['fits']
    print('target',report,flush=True)
    for seed in SEEDS:
        result = fit('linked', tensors, labels, seed, OUT)
        assert result['start']==control[str(seed)]['linked']['start']
        report['fits'][seed]=result
        (OUT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')


def predict():
    raw = (OUT/'fit.json').read_bytes()
    fit_info = json.loads(raw)
    assert fit_info['plan']==PLAN
    report = dict(plan=PLAN, fits=sha(raw))
    for split in SPLITS:
        tensors, _, data, _ = prepare(split, vocabulary(), isolate=True)
        raw = (PREVIOUS/(split+'.json')).read_bytes()
        assert sha(raw)==json.loads((ROOT/'links.json').read_text())['hashes'][split]
        old = json.loads(raw)
        assert old['keys']==[list(key(r)) for r in data['rows']]
        runs = {}
        for seed in SEEDS:
            runs[seed] = dict(linked=old['decisions'][str(seed)]['linked'],
                              isolated=infer('linked',tensors,data,seed,OUT,fit_info['fits'][str(seed)]))
        raw = json.dumps(dict(keys=old['keys'],decisions=runs),separators=(',',':')).encode()
        (OUT/(split+'.json')).write_bytes(raw)
        report[split] = sha(raw)
    print(report)
    (OUT/'frozen.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    if sys.argv[1:]==['train']:
        train()
    elif not sys.argv[1:]:
        predict()
    else:
        raise ValueError('expected train or no arguments')
