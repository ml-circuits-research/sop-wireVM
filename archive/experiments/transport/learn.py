"""Fit the two additions without re-fitting the base projection."""
import json
import os
import time
from pathlib import Path

import numpy as np

from data import extract, fields, fold, make_lexicon, readings, replay, split
from fit import train
from score import load
from source import sha
from wirevm.tools.discourse import Position, configuration
from wirevm.tools.transport import Atlas, candidates

PATH = Path(os.getenv('Y', '../external-data/wirevm/transport'))
ROOT = Path(__file__).parent


def prepare():
    start = time.monotonic()
    cat, rows = split('train')
    syntax = readings('train', cat, rows)
    meta, _ = load('history')
    vocab, _, _ = configuration(meta, cat)
    aliases, _ = extract(rows, fields(cat))
    lex = [make_lexicon(cat, group) for group in aliases]
    atlas = Atlas(cat)
    blocks, batch = [], []
    for i, d in enumerate(rows):
        for events, goal, _ in replay(d, syntax, lex[1-fold(d)]):
            pos = Position(events, vocab)
            for service, key, links, base, desc in candidates(pos, atlas, training=True):
                label = bool(goal and goal[0][0] == service and (key, links[0].value) in goal[1])
                batch.append((label, *base, *desc))
                if len(batch) >= 16384:
                    blocks.append(np.asarray(batch, np.float32))
                    batch = []
        if i and i % 2000 == 0:
            print(i, len(blocks)*16384, round(time.monotonic()-start), flush=True)
    if batch:
        blocks.append(np.asarray(batch, np.float32))
    data = np.concatenate(blocks)
    del blocks
    labels = data[:, 0].astype(np.uint8)
    report = dict(dialogues=len(rows), comparisons=len(data), positives=int(labels.sum()),
                  base=len(base), descriptors=len(desc), seed=8417)
    print(report, round(time.monotonic()-start), flush=True)
    archive = {}
    for kind, width in [('context', len(base)), ('relation', len(base)+len(desc))]:
        archive.update(train(data[:, 1:width+1], labels, kind))
        assert archive[kind+'_feature'].max() < width
        print('trained', kind, round(time.monotonic()-start), flush=True)
    dest = PATH/'transfer.npz'
    np.savez_compressed(dest, **archive)
    report.update(bytes=dest.stat().st_size, sha256=sha(dest.read_bytes()))
    (ROOT/'train.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    prepare()
