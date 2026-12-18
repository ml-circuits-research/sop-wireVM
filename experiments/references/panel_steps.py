"""Replay the mixed panel on a frozen archive and decompose the existing strict score."""
import json
import subprocess
import sys


def progress(rows):
    n = len(rows)
    if not n or any(len(r) != 12 or not all(type(hit) is bool for hit in r) for r in rows):
        raise ValueError("Expected nonempty sessions of 12 verdicts")
    steps = []
    for j in range(12):
        prior = sum(all(r[:j]) for r in rows)
        through = sum(all(r[:j+1]) for r in rows)
        steps.append(dict(step=j+1, passed=sum(r[j] for r in rows),
                          correct_before=prior, correct_through=through, first_error=prior-through,
                          conditional=through/prior if prior else None))
    complete = steps[-1]['correct_through']
    assert sum(s['first_error'] for s in steps) + complete == n
    return dict(sessions=n, complete=complete, steps=steps)


def check(stem):
    from measure import BASE, DEST, OUT, R, digest, save, selected
    spec, _ = selected(stem)
    old = R/'final-731'/(stem+'-test.jsonl')
    report = json.loads(old.with_suffix('.json').read_text())
    assert report['trace'] == digest(old) and report['archive'] == spec['sha256']
    with old.open() as stream:
        expected = [(r['session'], r['turn'], r['ok']) for r in map(json.loads, stream) if r['domain']=='paired']
    path = DEST/'paired.jsonl'
    panel = list(map(json.loads, path.read_text().splitlines()))
    assert len(expected) == len(panel) == 240
    payload = ''.join(json.dumps(dict(panel=True, groups=panel[i:i+2]))+'\n' for i in range(0, len(panel), 2))
    command = ['node', str(OUT.parent/'runner.mjs'), str(BASE), json.dumps(spec)]
    result = subprocess.check_output(command, text=True, input=payload)
    rows = [r for line in result.splitlines() for r in json.loads(line)]
    assert [(d['key'], d['side'], all(r)) for d, r in zip(panel, rows, strict=True)] == expected
    stats = progress(rows)
    stats.update(model=stem, archive=spec['sha256'], panel=digest(path), trace=report['trace'])
    save(OUT/'round'/(stem+'-731-panel.json'), stats)
    print(stem, [s['correct_through'] for s in stats['steps']], flush=True)


if __name__ == '__main__':
    for name in sys.argv[1:]:
        check(name)
