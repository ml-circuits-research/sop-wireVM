"""Change the reader while keeping exactly the same online selector and binder."""
import json
import os
from pathlib import Path
import random
import time

from prefixes import HERE, sha, source, timeline, Readings
from online import open_session

ENGINES = ('rvss', 'spacy-direct', 'brainvss', 'combvss')
PATH = Path(os.environ['BASE'])/'sample'
MODEL = HERE.parents[1]/'models/toolVSS/trajectory.zip'


def choose():
    catalog, dialogs = source('test')
    return catalog, sorted(dialogs, key=lambda d: sha(d[0].encode()))[:160]


def read_all():
    catalog, dialogs = choose()
    words = sorted({s for _, turns in dialogs for s, _ in turns})
    random.Random(3101).shuffle(words)
    reference = json.loads((HERE/'calendar-online.json').read_text())
    assert sha(MODEL.read_bytes()) == reference['sha256']
    year = json.loads((HERE/'frame-bindings.json').read_text())['folds_and_union'][-1]['year']
    meta = dict(archive=reference['sha256'], protocol=sha((HERE/'readers.md').read_bytes()),
                texts=len(words), order=sha(json.dumps(words).encode()), dialogues=len(dialogs), readers={})
    print('sample', len(words), flush=True)
    for engine in ENGINES:
        reader = Readings(engine)
        assert not reader.known.keys() & set(words), 'timing needs a fresh cache'
        start = time.monotonic()
        sops = reader.read(words, jobs=16, chunk=10000)
        elapsed = time.monotonic()-start
        assert reader.fresh == len(words)
        result = dict(seconds=round(elapsed, 3), unreadable=sum(not s for s in sops),
                      digest=sha(json.dumps(sops).encode()))
        bot = open_session(MODEL, catalog, year)
        rows = []
        for name, turns in dialogs:
            bot.reset()
            for i, (before, prior), msg, anchor in timeline(turns):
                prev = (before, reader.known[before], prior) if i else None
                step = bot.observe((msg, reader.known[msg]), previous=prev)
                if anchor:
                    move, proposal = step
                    proposed = [proposal.name, dict(proposal.signature[1])] if proposal else None
                    rows.append([name, i, move, proposed])
        raw = json.dumps(rows, sort_keys=True).encode()
        (PATH/(engine+'.json')).write_bytes(raw)
        result['decisions'] = sha(raw)
        meta['readers'][engine] = result
        print(engine, elapsed, result['unreadable'], flush=True)
    (HERE/'sample-frozen.json').write_text(json.dumps(meta, indent=2)+'\n')


if __name__ == '__main__':
    read_all()
