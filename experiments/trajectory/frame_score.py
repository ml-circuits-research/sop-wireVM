"""Effect of a declared reference frame on otherwise identical proposals."""
import argparse
import json
import numpy as np

from outcomes import HEAD, HERE, OUT, SEEDS, SPLITS, fetch, frozen, sha, source
from prefixes import timeline
from score import stats
from experiments.e37_planning.export import publish
from wirevm.tools.value_frames import kind


OPTIONS = ('literal', 'framed', 'shifted')
AUX = ('dialogue', 'turn', 'framed', 'shifted', 'framed_binds', 'shifted_binds', 'year_changed')


def rows_from(name, digest, header):
    return [{k: row[k] if k == 'dialogue' else int(row[k]) for k in header}
            for row in fetch(name, digest)]


def changes(split, primary):
    bound = frozen()
    report = json.loads((HERE/'frame-bindings.json').read_text())
    assert sha((HERE/'frames.md').read_bytes()) == report['protocol']
    values = {}
    for label in OPTIONS[1:]:
        for name in SPLITS[1:]:
            meta = report[label][name]
            assert meta['inputs'] == bound[name]['inputs'] and meta['keys'] == bound[name]['keys']
            raw = (OUT/(name+'-'+label+'.json')).read_bytes()
            assert sha(raw) == meta['sha256']
            if name == split:
                values[label] = json.loads(raw)
    _, dialogs = source(split)
    year = report['folds_and_union'][-1]['year']
    rows = []
    for name, turns in dialogs:
        for i, _, _, anchor in timeline(turns):
            if not anchor:
                continue
            idx = len(rows)
            case = primary[idx]
            assert (case['dialogue'], case['turn']) == (name, i)
            after = turns[i+1][1]
            record = dict(dialogue=name, turn=i, year_changed=0)
            actual = {}
            for label in OPTIONS[1:]:
                record[label] = record[label+'_binds'] = 0
                actual[label] = {}
                for j, proposal in enumerate(values[label][idx], 2):
                    if proposal is None:
                        continue
                    op, links = proposal
                    args = {k: v for k, v, step, _ in links if step <= i}
                    assert len(args) == len(links)
                    record[label] |= 1 << j
                    actual[label][j] = args
                    if j == case['goal']:
                        assert after and after[0] == tuple(op)
                        record[label+'_binds'] = int(args == after[1])
            for j, args in actual['framed'].items():
                moved = actual['shifted'].get(j, {})
                if any(kind(v) == 'day' and v[:4] == str(year) and
                       moved.get(k) == str(year+1)+v[4:] for k, v in args.items()):
                    record['year_changed'] |= 1 << j
            rows.append(record)
    assert len(rows) == len(primary)
    return rows


def analyze(primary, rows):
    assert len(rows) == len(primary)
    assert all((a['dialogue'], a['turn']) == (b['dialogue'], b['turn'])
               for a, b in zip(primary, rows, strict=True))
    table = [dict(a, **b) for a, b in zip(primary, rows, strict=True)]
    def col(k):
        return np.array([r[k] for r in table])
    target = col('goal')
    choice = np.stack([col('trajectory_'+str(seed)) for seed in SEEDS], axis=1)
    chosen = (1 << choice)[:, None, :]
    available = np.stack([col(k) for k in ('available', 'framed', 'shifted')], axis=1)[:, :, None]
    binds = np.stack([col(k) for k in ('binds', 'framed_binds', 'shifted_binds')], axis=1)[:, :, None]
    local = target >= 2
    exact = (choice == target[:, None])[:, None, :] & (binds == 1)
    issued = (chosen & available) != 0
    assert not np.any(exact & ~issued)
    tx = (chosen & col('transactional')[:, None, None]) != 0
    metrics = {
        'exact': (local, exact),
        'unseen_exact': (local & col('new').astype(bool), exact),
        'wrong': (local, issued & ~exact),
        'on_stay': (target == 0, issued),
        'on_departure': (target == 1, issued),
        'transaction_wrong': (target >= 0, tx & issued & ~exact),
        'gained': (local, exact & ~exact[:, :1]),
        'lost': (local, ~exact & exact[:, :1]),
    }
    results = stats(col('dialogue'), metrics, OPTIONS, ((1, 0),))
    shift = ((1 << choice) & col('year_changed')[:, None]) != 0
    return dict(decisions=len(rows), with_recorded_method=binds.sum(axis=0).ravel().tolist(),
                selected_year_changed=shift.sum(axis=0).tolist(),
                original_exact_year_changed=(shift & exact[:, 1]).sum(axis=0).tolist(), metrics=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    primary = json.loads((HERE/'results.json').read_text())
    prior = HERE/'frame-results.json'
    info = dict(protocol=sha((HERE/'frames.md').read_bytes()), arms=OPTIONS, results={})
    for s in SPLITS[1:]:
        name = 'frames-'+s
        base = rows_from('trajectory-'+s, primary['results'][s]['manifest'], HEAD)
        if args.verify:
            digest = json.loads(prior.read_text())['results'][s]['manifest']
            rows = rows_from(name, digest, AUX)
        else:
            rows = changes(s, base)
            digest = None
            if args.publish:
                digest = publish('toolVSS/'+name+'-v1', AUX, [tuple(r[k] for k in AUX) for r in rows])
                assert rows == rows_from(name, digest, AUX)
        outcome = analyze(base, rows)
        outcome['manifest'] = digest
        info['results'][s] = outcome
        print(s, outcome['with_recorded_method'], outcome['selected_year_changed'], flush=True)
        for key, x in outcome['metrics'].items():
            print(key, x['n'], np.mean(x['totals'], axis=1).round(2), flush=True)
    if args.verify:
        assert json.loads(json.dumps(info)) == json.loads(prior.read_text())
    else:
        (prior if args.publish else OUT/prior.name).write_text(json.dumps(info, indent=2)+'\n')
