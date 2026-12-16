"""Audit physical CSV sizes, split isolation and both round trips, per domain."""
from collections import Counter
import json
from wirevm import corpus, wireseq
from wirevm.sop import parse, serialize


def check(path):
    c = Counter()
    seen = {}
    for file in [path/'manifest.csv', *corpus.parts(path.name)]:
        with corpus.open_part(file) as f:
            c['max_lines'] = max(c['max_lines'], sum(1 for _ in f))
    for item, split, turns in corpus.load(path.name):
        if seen.setdefault(item, split) != split:
            raise ValueError('cross-split item')
        c[split + '_items'] += 1
        usable = all(all(t['circuits']) for t in turns) and (len(turns) > 1 or not turns[0]['role'])
        c[split + '_complete'] += usable
        for turn in turns:
            for sop in turn['circuits']:
                if not sop:
                    c['invalid'] += 1
                    continue
                wires = parse(sop)
                tokens = wireseq.wires_to_tokens(wires)
                back, errors = wireseq.tokens_to_wires(tokens)
                c['valid'] += 1
                c['wires'] += len(wires)
                if usable and split == 'train':
                    c['train_sentences'] += 1
                    c['train_wires'] += len(wires)
                c['sop_exact'] += parse(serialize(wires)) == wires
                c['tokens_exact'] += not errors and '<unk>' not in tokens and tokens == wireseq.wires_to_tokens(back)
    if c['valid'] != c['sop_exact'] or c['valid'] != c['tokens_exact'] or c['max_lines'] > 1000:
        raise ValueError((path, c))
    return c


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    paths = sorted(p.parent for p in corpus.ROOT.glob('*/manifest.csv'))
    with ProcessPoolExecutor(6) as pool:
        print(json.dumps(dict(zip([p.name for p in paths], pool.map(check, paths))), indent=2))
