"""Replay every held-out SODA wire through the incremental representation and inspect the training dictionary."""
from collections import Counter
import json
import numpy as np

from wirevm import corpus, reading, vss
from wirevm.decode_vsa import Prefix
from wirevm.sop import REF, parse


def rows(name, split):
    for _, part, turns in corpus.load(name):
        if part == split and all(all(t['circuits']) for t in turns) and len(turns) >= 2:
            for t in turns:
                yield from t['circuits']


def relative(ws):
    index = {w.id: i for i, w in enumerate(ws)}
    for i, w in enumerate(ws):
        yield w.type, tuple((k, kind, index[v]-i if kind == REF else v) for k, kind, v in w.slots)


def main():
    name = 'soda-spacy-v1'
    enc = vss.Positions('wireVSS', 512, reading.declared_schema())
    known = set()
    circuits = set(rows(name, 'train'))
    for sop in circuits:
        known.update(relative(parse(sop)))
    stats = Counter()
    for sop in rows(name, 'test'):
        ws = parse(sop)
        target = enc.sentence(sop)
        prefix = Prefix(enc, max_wires=len(ws))
        stats['sentences'] += 1
        stats['known_sentence'] += sop in circuits
        stats['over_24_wires'] += len(ws) > 24
        covered = True
        for (kind, slots), value in zip(relative(ws), target, strict=True):
            stats['wires'] += 1
            found = (kind, slots) in known
            stats['known_wire'] += found
            covered &= found
            for _, typ, delta in slots:
                if typ == REF:
                    stats['forward' if delta > 0 else 'backward'] += 1
            proposal = prefix.candidate(kind, slots)
            if proposal is None or not np.array_equal(proposal[0], value):
                raise ValueError('training and incremental vectors differ')
            prefix.append(kind, slots, proposal)
            stats['identical'] += 1
        if prefix.pending:
            raise ValueError('unsatisfied references')
        stats['all_wires_known'] += covered
    print(json.dumps(dict(stats, dictionary=len(known), schema=enc.contract.schema['header']), indent=2))


if __name__ == '__main__':
    main()
