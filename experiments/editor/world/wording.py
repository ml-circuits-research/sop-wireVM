"""Retest identical edits with the frozen training-style phrasing control."""
import gzip
import json
import sys
from collections import Counter
from hashlib import sha256

from compare import HERE, SPEC, WORK, Gemma, Wires, episodes, fingerprint, run


def key(r):
    return r['source'],r['session'],r['turn']


def prepare():
    path = WORK.parent / 'next/paired-wording.json.gz'
    payload = gzip.decompress(path.read_bytes())
    panel = json.loads(payload)
    assert sha256((HERE / 'revision/dataset.json').read_bytes()).hexdigest() == panel['dataset']
    pairs = {a[0]['session']:(a,b) for a,b in panel['pairs']}
    groups = []
    excluded = Counter()
    for ep in episodes(('test',)):
        if not ep[0]['source'].startswith('studio-'):
            continue
        pair = pairs.pop(ep[0]['session'],None)
        if pair is None:
            excluded[ep[0]['source']] += len(ep)
            continue
        variant = []
        for row, a, b in zip(ep,*pair,strict=True):
            assert key(row) == key(a) == key(b)
            assert row['text'] == a['text'] and row['syntax'] == a['syntax']
            assert a['calls'] == b['calls'] and a['state'] == b['state']
            # Keep this edition's state, calls, reference effects and speaker roles.
            variant.append(dict(row,text=b['text'],syntax=b['syntax']))
        groups.append(variant)
    assert not pairs and sum(excluded.values()) == sum(panel['excluded'].values())
    return groups, dict(panel_sha256=sha256(payload).hexdigest(), excluded=excluded)


def measure(mode, groups, meta):
    folder = SPEC.parent / 'comparison'
    counts = json.loads((folder / (mode+'-total.json')).read_text())
    assert counts['manifest'] == fingerprint() and counts['model'] == mode
    test = json.loads((WORK / (mode+'-test.json')).read_text())
    held = {key(r):r for r in test if r['source'].startswith('studio-')}
    policy = Gemma() if mode == 'toolLLM' else Wires(mode, 'cpu')
    rows, _ = run(policy,'test',64,paired_groups=groups)
    changes = Counter()
    areas = {}
    for b in rows:
        a = held.pop(key(b))
        assert a['target'] == b['target']
        if 'board' not in a['metrics']:
            continue
        if a['text'] != b['text']:
            changes['current_text'] += 1
        if a['turn'] == '0':
            changes['first_turn'] += 1
        ok, other = a['metrics']['board'], b['metrics']['board']
        for domain in ('all_edits',a['source']):
            stat = areas.setdefault(domain,Counter())
            stat['total'] += 1
            stat['held_out'] += ok
            stat['training_style'] += other
            stat['only_held_out'] += ok and not other
            stat['only_training_style'] += other and not ok
    assert len(held) == sum(meta['excluded'].values())
    report = dict(model=mode,dataset=fingerprint(),**meta,changes=changes,edits=areas)
    (folder / (mode+'-wording.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(mode,areas['all_edits'],areas['studio-typography'],flush=True)


if __name__ == '__main__':
    groups, meta = prepare()
    for mode in sys.argv[1:]:
        measure(mode,groups,meta)
