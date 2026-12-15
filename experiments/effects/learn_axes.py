"""Cross-fit the effects used for each training question by whole dialogue."""
from collections import Counter
import json
import time
import numpy as np

from observed import inputs, orient, half, ROOT, PATH, sha
from fit import train
from wirevm.tools.effects import tokens


def main():
    started = time.monotonic()
    data, replies, syntax = inputs('train')
    counts = Counter()
    for row in data['rows']:
        counts.update(sorted(tokens(syntax[row['obs']['utterance']])[0]))
    vocab = tuple(k for k, _ in counts.most_common(80))
    bases = [orient(data, replies, syntax, i) for i in range(2)]
    print('oriented', round(time.monotonic()-started), flush=True)
    xs, target = [], []
    for r in data['rows']:
        o = r['obs']
        sop = syntax[o['utterance']]
        if sop:
            index = bases[1-half(r)][o['service']]
            xs.append(index.features(sop, o['visible'], vocab))
            target.extend(k in r['requested'] for k in index.axes)
    x = np.concatenate(xs)
    del xs, bases
    y = np.asarray(target, np.uint8)
    print('shapes', x.shape, int(y.sum()), round(time.monotonic()-started), flush=True)
    archive = train(x, y, 'effect')
    archive['vocabulary'] = np.array(vocab)
    dest = PATH/'effects.npz'
    np.savez_compressed(dest, **archive)
    report = dict(bytes=dest.stat().st_size, sha256=sha(dest.read_bytes()), rows=len(x),
                  positive=int(y.sum()), width=x.shape[1], train_messages=len(data['rows']))
    (ROOT/'fit.json').write_text(json.dumps(report, indent=2)+'\n')
    print(report, round(time.monotonic()-started), flush=True)


if __name__ == '__main__':
    main()
