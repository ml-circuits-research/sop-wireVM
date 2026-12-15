"""One wider fit against the sealed toolVSS combined projection."""
import json
import sys
import time
import numpy as np

from automatic import ROOT, REPORT, sha, training_set, fit, load, infer, propose


def train():
    data, tensors, targets, vocab, cohort = training_set()
    original = json.loads((REPORT/'automatic-fit.json').read_text())
    assert all(original[k] == v for k, v in cohort.items())
    started = time.monotonic()
    weights = fit('large', tensors, targets, vocab)
    print('Fit seconds', round(time.monotonic()-started, 1), flush=True)
    report = dict(large=weights, signals_sha256=cohort['signals_sha256'],
                  protocol=sha((ROOT/'capacity.md').read_bytes()))
    labels = targets.cpu().numpy().astype(bool)
    for arm in ('combined', 'large'):
        words, net = load(arm, weights if arm == 'large' else None)
        assert words == vocab
        selected = infer(arm, net, tensors, data)
        decisions = np.zeros_like(labels)
        for i, (r, keys) in enumerate(zip(data['rows'], selected, strict=True)):
            spec = data['schema'][r['obs']['service']]
            decisions[i, :len(spec)] = [k in keys for k in spec]
        present = labels.any(axis=1)
        exact = (labels == decisions).all(axis=1)
        report[arm+'_training'] = dict(requests=int(present.sum()), correct=int(exact[present].sum()),
                                        empty=int((~present).sum()), unsolicited=int((~exact[~present]).sum()))
        print(arm, report[arm+'_training'], flush=True)
    (REPORT/'capacity-fit.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    if sys.argv[1:] == ['train']:
        train()
    else:
        recorded = json.loads((REPORT/'capacity-fit.json').read_text())
        assert recorded['protocol'] == sha((ROOT/'capacity.md').read_bytes())
        for split in ('dev', 'test'):
            propose(split, large=recorded['large'])
