"""One small batch of signed training sessions, no model, dev or test rows."""
from collections import Counter
from itertools import chain
import json

from recipes import DEST, episodes, provenance, reserved, supplements


def sample():
    root = DEST / 'typed'
    prepared = json.loads((root / 'prepared.json').read_text())
    for name, value in provenance('typed').items():
        assert prepared[name] == value
    stamps = json.loads((root / 'menu.json').read_text())['stamps']
    counts = Counter()
    # Cover translated 60-action recipes and new 66-action programs. Choose
    # whole sessions before encoding. Selection criteria never reach observer.
    for group in episodes(('train',)):
        if any(map(reserved, group)):
            continue
        calls = ' '.join(r['calls'] for r in group)
        if any(r['example'] == 'context' for r in group):
            kind = 'context'
        elif 'tool.draw-' in calls:
            kind = 'drawing'
        elif 'tool.dialog-relate' in calls:
            kind = 'translated'
        else:
            kind = 'social'
        if counts[kind] < 4:
            counts[kind] += 1
            yield group
        if sum(counts.values()) == 16:
            break
    assert sum(counts.values()) == 16
    for group in supplements(stamps, ('train',)):
        key = group[0]['module']
        if counts[key] < 4:
            assert not any(map(reserved, group))
            counts[key] += 1
            yield group
    assert sum(counts.values()) == 32


if __name__ == '__main__':
    rows = list(sample())
    assert all(row['split'] == 'train' for row in chain.from_iterable(rows))
    print(json.dumps(rows, separators=(',', ':')))
