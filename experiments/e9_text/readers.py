"""Fresh, single-worker, paired reader test. No source from test is used for fitting."""
import argparse
import itertools
import json
import random
import re
import tempfile
import time
from pathlib import Path

from wirevm import reading, textdata, wireseq
from wirevm.sop import parse, serialize


def tokens(circuit):
    return wireseq.wires_to_tokens(parse(circuit))


def round_trip(circuit):
    seq = tokens(circuit)
    back, errors = wireseq.tokens_to_wires(seq)
    return not errors and tokens(serialize(back)) == seq and '<unk>' not in seq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source', type=Path)
    ap.add_argument('--limit', type=int, default=256)
    args = ap.parse_args()
    with args.source.open() as f:
        items = sorted({s for line in itertools.islice(f, 2000) for t in json.loads(line)['turns']
                        for s in textdata.sentences(re.sub(r'\s+', ' ', t['text']))})
    texts = random.Random(1).sample(items, args.limit)
    report = {'sample': len(texts)}
    results = {}
    for name in ('rvss', 'brainvss', 'spacy-direct'):
        with tempfile.TemporaryDirectory() as tmp:
            reading.LOCAL = reading.KEPT = tmp
            reader = reading.Readings(name)
            start = time.monotonic()
            found = reader.read(texts)
            elapsed = time.monotonic() - start
        results[name] = found
        valid = [c for c in found if c]
        report[name] = {'seconds_including_startup': round(elapsed, 3), 'valid': len(valid),
                        'sop_exact': sum(parse(serialize(parse(c))) == parse(c) for c in valid),
                        'tokens_exact_up_to_ids': sum(round_trip(c) for c in valid)}
    for a, b in itertools.combinations(results, 2):
        pairs = [(x, y) for x, y in zip(results[a], results[b]) if x and y]
        report[a + '/' + b] = {'both_valid': len(pairs), 'same_tokens': sum(tokens(x) == tokens(y) for x, y in pairs)}
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
