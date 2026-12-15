"""Stream each recorded prefix through the two compact archives, without future labels."""
from pathlib import Path
from time import monotonic
import json

import numpy as np

from folds import HERE, PLAN, CACHE
from prefixes import HERE as PREVIOUS, SPLITS, sha, source, read, timeline
from reviews import load_json
from online import open_session
from wirevm.tools.obligations import EvidenceCheck, ReviewedSession


MODELS = Path('models/toolVSS')
PARENT = MODELS/'trajectory-transfer.zip'
ADDON = MODELS/'obligations.npz'


def session_for(schema, year):
    expected = load_json(PREVIOUS/'transfer-online.json')['sha256']
    check = load_json(HERE/'frozen.json')
    if sha(PARENT.read_bytes()) != expected or sha(ADDON.read_bytes()) != check['weights'] or check['protocol'] != PLAN:
        raise ValueError('incorrect selector or reviewer')
    with np.load(ADDON, allow_pickle=False) as params:
        return ReviewedSession(open_session(PARENT, schema, year), EvidenceCheck(params))


def replay(split):
    ref = load_json(HERE/'frozen.json')['held'][split]
    raw = (CACHE/(split+'-scores.json')).read_bytes()
    assert ref['sha256'] == sha(raw)
    expected = {tuple(r['key']):r for r in json.loads(raw)}
    year = load_json(PREVIOUS/'frame-bindings.json')['folds_and_union'][-1]['year']
    schema, dialogues = source(split)
    syntax, inputs = read(dialogues)
    assert inputs == load_json(PREVIOUS/'frame-bindings.json')['framed'][split]['inputs']
    session = session_for(schema, year)
    durations = []
    selected = []
    count = accepted = changed = ranked = flags = 0
    for name, turns in dialogues:
        session.reset()
        for i, (before, call), user, anchor in timeline(turns):
            previous = (before, syntax[before], call) if i else None
            start = monotonic()
            step = session.observe((user, syntax[user]), previous=previous)
            durations.append(monotonic()-start)
            if not anchor:
                assert step is None
                continue
            count += 1
            move, report = step
            p = expected.pop((name, i), None)
            assert (move >= 2) == (p is not None) == (report is not None)
            if p is None:
                continue
            selected.append(durations[-1])
            assert tuple(p['method']) == report['method']
            assert p['values'] == {k:l.value for k,l in report['evidence'].items()}
            assert p['holes'] == list(report['unresolved'])
            kept = bool(report['accepted'])
            accepted += kept
            changed += int(kept != (p['confidence'] >= .5))
            order = [k for k, _ in report['review']]
            best = sorted(range(len(p['fields'])), key=lambda j:-p['gaps'][j])
            ranked += int(order != [p['fields'][j] for j in best])
            flags += int({k for k, v in report['review'] if v >= .5} !=
                         {k for k, v in zip(p['fields'], p['gaps'], strict=True) if v >= .5})
    assert not expected and count == ref['observations'] and len(selected) == ref['selected']
    def ms(t):
        return np.round(np.quantile(t, [.5, .95])*1000, 4).tolist()
    return dict(turns=len(durations), eligible=count, reviews=len(selected), kept=accepted,
                retention_changes=changed, role_order_changes=ranked, flag_changes=flags,
                milliseconds=ms(durations), reviewed_milliseconds=ms(selected))


if __name__ == '__main__':
    results = {}
    for s in SPLITS[1:]:
        results[s] = replay(s)
        print(s, results[s], flush=True)
    data = dict(parent=sha(PARENT.read_bytes()), addon=sha(ADDON.read_bytes()),
                compressed_bytes=ADDON.stat().st_size, results=results)
    (HERE/'replay.json').write_text(json.dumps(data, indent=2)+'\n')
