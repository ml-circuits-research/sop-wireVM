"""Change only the training signal, then use the unchanged combined inference path."""
import json
import sys
import numpy as np
from automatic import ROOT, REPORT, PATH, sha, training_set, fit, tensor, propose
from streams import read, key
from wirevm.tools.effects import boolean_anchors, boolean_echo, distinctive_terms, echo_coordinates


def prepare(*, boolean=False):
    observations = read('train')
    data, tensors, targets, vocab, cohort = training_set(observations)
    expected = json.loads((REPORT/'automatic-fit.json').read_text())
    assert all(expected[k] == v for k, v in cohort.items())
    replies = observations[1]
    if boolean:
        owners = boolean_anchors(data['schema'])
        additional = boolean_echo
    else:
        owners = {k: distinctive_terms(spec) for k, spec in data['schema'].items()}
        additional = echo_coordinates
    original = targets.cpu().numpy()
    augmented = original.copy()
    for i, row in enumerate(data['rows']):
        obs = row['obs']
        service = obs['service']
        schema = data['schema'][service]
        extra = additional(obs, schema, replies[key(row)], owners[service])
        for j, field in enumerate(schema):
            if field in extra:
                augmented[i, j] = 1
    assert np.all(augmented >= original)
    protocol = 'boolean.md' if boolean else 'echo.md'
    report = dict(protocol=sha((ROOT/protocol).read_bytes()),
                  original_targets=cohort['signals_sha256'], targets=sha(augmented.tobytes()),
                  added=int((augmented-original).sum()), changed=int((augmented != original).any(axis=1).sum()),
                  active=int(augmented.any(axis=1).sum()), multiple=int((augmented.sum(axis=1)>1).sum()))
    print(report, flush=True)
    return tensors, targets, tensor(augmented), vocab, expected, report


def train(*, boolean=False):
    tensors, targets, augmented, vocab, expected, report = prepare(boolean=boolean)
    if boolean:
        # Preserve the earlier broad experiment, including its checkpoint.
        report['boolean'] = fit('boolean', tensors, augmented, vocab)
        assert report['boolean']['start'] == expected['combined']['start']
        (PATH/'boolean-fit.json').write_text(json.dumps(report, indent=2)+'\n')
        return
    control = fit('combined', tensors, targets, vocab)
    assert control == expected['combined']
    report['control'] = control['sha256']
    report['echo'] = fit('echo', tensors, augmented, vocab)
    assert report['echo']['start'] == control['start']
    assert report['echo']['parameters'] == control['parameters']
    (REPORT/'echo-fit.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    if sys.argv[1:] in (['train'], ['train', '--boolean']):
        train(boolean='--boolean' in sys.argv)
    elif not sys.argv[1:]:
        recorded = json.loads((REPORT/'echo-fit.json').read_text())
        assert recorded['protocol'] == sha((ROOT/'echo.md').read_bytes())
        for split in ('dev', 'test'):
            propose(split, echo=recorded['echo'])
    else:
        raise ValueError('expected train [--boolean] or no option')
