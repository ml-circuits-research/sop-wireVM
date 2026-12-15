"""Paired outcomes per turn, dialogue and disjoint text collision."""
import argparse
import json
import numpy as np

from outcomes import ALL, HEAD, HERE, OUT, PLAN, SEEDS, fetch, ledgers, sha


def stats(groups, metrics, arms=ALL, deltas=((2, 1), (1, 0), (2, 3))):
    """Each draw resamples clusters, sharing all seeds, numerators and denominators."""
    if not len(groups):
        return {}
    _, idx = np.unique(groups, return_inverse=True)
    m = len(metrics)
    size = idx.max()+1
    k = 1+len(deltas)
    sums = np.zeros((size, m, k), np.float64)
    result = {}
    for i, (key, (use, score)) in enumerate(metrics.items()):
        assert use.shape == (len(idx),) and score.shape[:2] == (len(idx), len(arms)) and score.shape[2] > 0
        counts = score[use].sum(axis=0)
        record = dict(n=int(use.sum()), totals=counts.tolist())
        result[key] = record
        active = idx[use]
        np.add.at(sums[:, i, 0], active, 1)
        mean = score[use].mean(axis=2)
        for j, (a, b) in enumerate(deltas, 1):
            np.add.at(sums[:, i, j], active, mean[:, a]-mean[:, b])
    rng = np.random.default_rng(8417)
    draw = []
    for _ in range(100):
        sample = rng.integers(size, size=(100, size))
        weights = np.stack([np.bincount(row, minlength=size) for row in sample])
        values = (weights @ sums.reshape(size, -1)).reshape(100, m, k)
        denominator = values[:, :, :1]
        draw.append(values[:, :, 1:]/np.where(denominator == 0, np.nan, denominator))
    draws = np.concatenate(draw)
    for i, record in enumerate(result.values()):
        n = record['n']
        if not n:
            continue
        for j, (a, b) in enumerate(deltas):
            v = draws[:, i, j]
            q = np.nanquantile(v, [.025, .975])
            delta = sums[:, i, j+1].sum()/n
            record[arms[a]+'-'+arms[b]] = [round(float(x)*100, 4) for x in (delta, *q)]
    return result


def report(rows):
    names = [r['dialogue'] for r in rows]
    cols = {k: np.array([r[k] for r in rows]) for k in HEAD if k != 'dialogue'}
    p = np.stack([cols[f'{a}_{s}'] for a in ALL for s in SEEDS], axis=1)
    p = p.reshape(-1, len(ALL), len(SEEDS))
    target = cols['goal']
    local = target >= 2
    none = target == 0
    away = target == 1
    same = target[:, None, None] == p
    yes = np.ones(len(rows), bool)
    issued = (cols['available'][:, None, None] & (1 << p)) != 0
    tx = (cols['transactional'][:, None, None] & (1 << p)) != 0
    active_tx = (cols['transactional'] & (1 << target)) != 0
    exact = same & (cols['binds'][:, None, None] == 1)
    success = np.where(local[:, None, None], exact, same)
    assert not np.any(exact & ~issued)
    read = cols['read']
    asked = np.isin(read, (1, 2, 3))
    empty = np.isin(read, (0, 4))
    tests = {
        'movement': (yes, same), 'local_method': (local, same),
        'local_exact': (local, exact), 'local_wrong': (local, issued & ~exact),
        'local_blocked': (local, (p >= 2) & ~issued),
        'unseen_exact': (local & cols['new'].astype(bool), exact),
        'departure': (away, p == 1), 'on_departure': (away, issued),
        'stay': (none, p == 0), 'on_stay': (none, issued),
        'transaction_exact': (active_tx, exact), 'transaction_wrong': (yes, tx & issued & ~exact),
        'on_stay_transaction': (none, tx & issued),
        'read_lost': (asked, (p != 0) & (read[:, None, None] == 2)),
        'read_wrong_prevented': (asked, (p != 0) & (read[:, None, None] == 3)),
        'read_unsolicited_prevented': (empty, (p != 0) & (read[:, None, None] == 4)),
    }
    result = dict(decisions=len(rows), bindable=int(cols['binds'].sum()),
                  obligations=int(local.sum()), proposal_for_true_method=int(((cols['available'] & (1 << target)) != 0).sum()),
                  original_reads=[int((read == i).sum()) for i in range(5)], turns=stats(names, tests))
    dialogs, idx = np.unique(names, return_inverse=True)
    has_local = np.bincount(idx, weights=local) > 0
    full = np.ones((len(dialogs), len(ALL), len(SEEDS)), bool)
    np.logical_and.at(full, idx, success)
    result['trajectories'] = stats(dialogs, {'all': (has_local, full)})
    for col in ('pair', 'strict'):
        pairs = cols[col]
        order = np.flatnonzero(pairs > 0)
        order = order[np.argsort(pairs[order])].reshape(-1, 2)
        assert len(np.unique(np.array(names)[order])) == order.size
        assert np.all(target[order[:, 0]] != target[order[:, 1]])
        paired = same[order].all(axis=1)
        assert not paired[:, 0].any()
        if col == 'strict':
            assert not paired[:, 1].any()
        result[col] = stats(np.arange(len(order)), {
            'movement': (np.ones(len(order), bool), paired),
            'including_bindings': (np.ones(len(order), bool), success[order].all(axis=1))})
    return result


def run(publish, verify):
    record = dict(protocol=PLAN, arms=ALL, seeds=SEEDS, results={})
    if verify:
        prior = json.loads((HERE/'results.json').read_text())
        assert prior['protocol'] == PLAN
        def saved():
            for split, result in prior['results'].items():
                digest = result['manifest']
                rows = [{k: row[k] if k == 'dialogue' else int(row[k]) for k in HEAD}
                        for row in fetch('trajectory-'+split, digest)]
                yield split, rows, digest
        datasets = saved()
    else:
        datasets = ledgers(publish)
    for split, rows, digest in datasets:
        result = report(rows)
        result['manifest'] = digest
        record['results'][split] = result
        print(split, result['bindable'], result['obligations'], flush=True)
        for name, details in result['turns'].items():
            print(name, details['n'], np.mean(details['totals'], axis=1).round(2), flush=True)
    if verify:
        assert json.loads(json.dumps(record)) == prior
        print('Both published ledgers reproduce every aggregate.')
    else:
        dest = (HERE if publish else OUT)/'results.json'
        dest.write_text(json.dumps(record, indent=2)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--publish', action='store_true')
    p.add_argument('--verify', action='store_true')
    args = p.parse_args()
    run(args.publish, args.verify)
