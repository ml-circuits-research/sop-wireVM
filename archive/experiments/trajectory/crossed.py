"""Post-score check of whether the history effect persists with typed witnesses."""
import json
import numpy as np

from outcomes import ALL, HEAD, HERE, SPLITS, SEEDS
from frame_score import AUX, rows_from
from score import stats


def measure(split, base, extension):
    primary = rows_from('trajectory-'+split, base['manifest'], HEAD)
    companion = rows_from('frames-'+split, extension['manifest'], AUX)
    assert [(r['dialogue'], r['turn']) for r in primary] == [(r['dialogue'], r['turn']) for r in companion]
    names = [r['dialogue'] for r in primary]
    target = np.array([r['goal'] for r in primary])
    local = target >= 2
    pred = np.array([[[r[f'{a}_{s}'] for s in SEEDS] for a in ALL] for r in primary])
    same = pred == target[:, None, None]
    binds = np.array([r['framed_binds'] for r in companion], bool)[:, None, None]
    active = ((1 << pred) & np.array([r['framed'] for r in companion])[:, None, None]) > 0
    exact = same & binds
    failed = active & ~exact
    result = stats(names, {'local_exact': (local, exact), 'local_wrong': (local, failed),
                           'wrong_anywhere': (target >= 0, failed)})
    dialogs, idx = np.unique(names, return_inverse=True)
    has_local = np.bincount(idx, weights=local) > 0
    full = np.ones((len(dialogs), len(ALL), len(SEEDS)), bool)
    np.logical_and.at(full, idx, np.where(local[:, None, None], exact, same))
    result.update(stats(dialogs, {'trajectory_complete': (has_local, full)}))
    assert result['local_exact']['totals'][2] == extension['metrics']['exact']['totals'][1]
    pairs = np.array([r['pair'] for r in primary])
    order = np.flatnonzero(pairs > 0)
    order = order[np.argsort(pairs[order])].reshape(-1, 2)
    paired = np.where(local[:, None, None], exact, same)[order].all(axis=1)
    result.update(stats(np.arange(len(order)), {'paired': (np.ones(len(order), bool), paired)}))
    return result


if __name__ == '__main__':
    base = json.loads((HERE/'results.json').read_text())['results']
    extra = json.loads((HERE/'frame-results.json').read_text())['results']
    results = {s:measure(s, base[s], extra[s]) for s in SPLITS[1:]}
    for name, scores in results.items():
        for label, x in scores.items():
            means = np.mean(x['totals'], axis=1)
            print(name, label, x['n'], means.round(1), (means*100/x['n']).round(2), x['trajectory-exchange'])
    (HERE/'crossed.json').write_text(json.dumps(dict(arms=ALL, seeds=SEEDS, results=results), indent=2)+'\n')
