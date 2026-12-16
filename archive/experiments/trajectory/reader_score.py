"""Score crossed training readers and the smaller frozen inference-only comparison."""
import argparse
import json
import numpy as np

from prefixes import HERE, OUT, SEEDS, source, timeline, label, sha
from wirevm.tools.trajectory import coordinates
from experiments.e37_planning.export import publish
from frame_score import rows_from
from score import stats


ARMS = ('rvss_rvss', 'direct_rvss', 'direct_direct', 'rvss_direct')


def predictions(split, arms, report):
    if split == 'sample':
        for arm in arms:
            raw = (OUT/'sample'/(arm+'.json')).read_bytes()
            assert sha(raw) == report['readers'][arm]['decisions']
            yield arm, json.loads(raw)
        return
    meta = report['held'][split]
    path = OUT/(split+'-readers.npz')
    assert sha(path.read_bytes()) == meta['choices']
    with np.load(path) as d:
        for arm in arms:
            train, infer = arm.split('_')
            source_ = OUT if train == 'rvss' else OUT/'direct'
            name = 'framed' if arm == 'rvss_rvss' else 'infer-'+infer
            raw = (source_/(split+'-'+name+'.json')).read_bytes()
            assert sha(raw) == meta[arm]
            decisions = np.array([d[f'{arm}_{s}'] for s in SEEDS]).T
            yield arm, (decisions, json.loads(raw))


def cases(split, arms, report):
    if split == 'sample':
        from sample import choose
        catalog, dialogs = choose()
    else:
        catalog, dialogs = source(split)
    frames = coordinates(catalog)
    frozen = dict(predictions(split, arms, report))
    rows = []
    for name, turns in dialogs:
        for i, _, message, old in timeline(turns):
            if not old:
                continue
            idx = len(rows)
            opts = frames[old[0]]
            call = turns[i+1][1]
            truth = label(opts, call)
            tx = sum(1 << j for j, m in enumerate(opts, 2) if m.transactional)
            row = dict(dialogue=name, turn=i, goal=truth, transaction=tx)
            for arm in arms:
                if split == 'sample':
                    d, k, move, proposal = frozen[arm][idx]
                    assert (d, k) == (name, i)
                    actions = [(move, proposal)]
                else:
                    moves, available = frozen[arm]
                    actions = []
                    for move in moves[idx].tolist():
                        p = available[idx][move-2] if move >= 2 else None
                        if p:
                            p = [p[0], {k:v for k,v,step,_ in p[1] if step <= i}]
                        actions.append((move, p))
                for j, (move, proposal) in enumerate(actions):
                    if proposal:
                        assert tuple(proposal[0]) == opts[move-2].name
                    exact = proposal and truth == move and proposal[1] == call[1]
                    row[f'{arm}_{j}'] = -move if move >= 2 and not proposal else move
                    row[f'{arm}_exact_{j}'] = int(bool(exact))
            rows.append(row)
    return rows


def metrics(rows, arms, seeds):
    def col(key):
        return np.array([r[key] for r in rows])
    def table(label):
        return np.stack([col(f'{a}{label}_{i}') for a in arms for i in range(seeds)], 1).reshape(
            len(rows), len(arms), seeds)
    target = col('goal')
    local = target >= 2
    p = table('')
    same = (np.abs(p) == target[:, None, None])
    exact = table('_exact').astype(bool)
    proposed = p >= 2
    assert not np.any(exact & ~(proposed & same))
    wrong = proposed & ~exact
    tx = (col('transaction')[:, None, None] & (1 << np.abs(p))) > 0
    all_ = target >= 0
    delta = [(i, 0) for i in range(1, len(arms))]
    if seeds == len(SEEDS):
        delta.append((2, 1))
    scores = stats(col('dialogue'), dict(movement=(all_, same), method=(local, same),
        local_exact=(local, exact), local_wrong=(local, wrong), on_stay=(target == 0, proposed),
        on_departure=(target == 1, proposed), wrong_all=(all_, wrong),
        wrong_transaction=(all_, tx & wrong)), arms, delta)
    ds, idx = np.unique(col('dialogue'), return_inverse=True)
    used = np.bincount(idx, weights=local) > 0
    achieved = np.ones((len(ds), len(arms), seeds), bool)
    np.logical_and.at(achieved, idx, np.where(local[:, None, None], exact, same))
    scores.update(stats(ds, {'trajectory': (used, achieved)}, arms, delta))
    return scores


def run(sample, write, verify):
    if sample:
        from sample import ENGINES
        arms, splits, tag, seeds = ENGINES, ('sample',), 'sample', SEEDS[:1]
    else:
        arms, splits, tag, seeds = ARMS, ('dev','test'), 'readers', SEEDS
    frozen = json.loads((HERE/(tag+'-frozen.json')).read_text())
    assert frozen['protocol'] == sha((HERE/'readers.md').read_bytes())
    dest = HERE/(tag+'-results.json')
    report = dict(arms=arms, seeds=seeds, protocol=frozen['protocol'], results={})
    for split in splits:
        domain = 'readers-'+split
        if verify:
            old = json.loads(dest.read_text())['results'][split]
            digest = old['manifest']
            rows = rows_from(domain, digest, old['columns'])
        else:
            rows = cases(split, arms, frozen)
            digest = None
            if write:
                head = tuple(rows[0])
                digest = publish('toolVSS/'+domain+'-v1', head, [tuple(r[k] for k in head) for r in rows])
                assert rows == rows_from(domain, digest, head)
        data = metrics(rows, arms, len(seeds))
        if not sample:
            prior = json.loads((HERE/'frame-results.json').read_text())['results'][split]['metrics']
            assert data['local_exact']['totals'][0] == prior['exact']['totals'][1]
            assert data['local_wrong']['totals'][0] == prior['wrong']['totals'][1]
        report['results'][split] = dict(manifest=digest, columns=list(rows[0]), metrics=data)
        for k, v in data.items():
            print(split, k, v['n'], np.mean(v['totals'], axis=1).round(1), v[arms[1]+'-'+arms[0]], flush=True)
    if verify:
        assert json.loads(json.dumps(report)) == json.loads(dest.read_text())
    else:
        if not write:
            dest = OUT/dest.name
        dest.write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--sample', action='store_true')
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    run(args.sample, args.publish, args.verify)
