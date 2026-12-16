"""Evaluate complete proposals and predicted residuals using frozen paired decisions."""
import argparse
import json

import numpy as np

from folds import HERE, CACHE, PLAN
from prefixes import HERE as PREVIOUS, SPLITS, source, sha, timeline
from reviews import load_json
from frame_score import rows_from
from score import stats
from wirevm.tools.trajectory import coordinates
from experiments.e37_planning.export import publish


HEAD = tuple('dialogue turn unseen goal move complete exact transaction residual weak learned hit_gap '
             'exists_gap flagged ready motion_rank product_rank learned_rank'.split())
ARMS = ('motion', 'product', 'learned')


def outcomes(split, baseline, frozen):
    raw = (CACHE/(split+'-scores.json')).read_bytes()
    assert sha(raw) == frozen['sha256']
    proposals = {tuple(r['key']):r for r in json.loads(raw)}
    original = baseline['results'][split]
    previous = rows_from('readers-'+split, original['manifest'], original['columns'])
    schema, ds = source(split)
    menus = coordinates(schema)
    seen = set(coordinates(source('train')[0]))
    rows, order = [], []
    for name, turns in ds:
        for i, _, _, old in timeline(turns):
            if not old:
                continue
            idx = len(rows)
            parent = previous[idx]
            assert (name, i) == (parent['dialogue'], parent['turn'])
            p = proposals.pop((name, i), None)
            move = parent['direct_rvss_0']
            exact = parent['direct_rvss_exact_0']
            assert (p is not None) == (abs(move) >= 2)
            row = dict.fromkeys(HEAD, 0)
            row.update(dialogue=name, turn=i, unseen=int(old[0] not in seen),
                       goal=parent['goal'], move=abs(move), exact=exact)
            if p:
                contract = menus[old[0]][abs(move)-2]
                assert contract.name == tuple(p['method'])
                assert p['complete'] == (move >= 2)
                row.update(complete=int(p['complete']), transaction=int(p['transaction']),
                           flagged=int(max(p['gaps'], default=0) >= .5), ready=int(p['confidence'] >= .5))
                assert row['ready'] <= row['complete']
                if abs(move) == row['goal']:
                    call = turns[i+1][1]
                    assert call[0] == contract.name
                    missing = {j for j, k in enumerate(p['fields']) if
                               k in p['holes'] or call[1].get(k) != p['values'].get(k)}
                    assert set(call[1]) <= set(p['fields'])
                    assert exact == int(not missing)
                    row['residual'] = len(missing)
                    if missing:
                        row['weak'] = int(np.argmin(p['support']) in missing)
                        row['learned'] = int(np.argmax(p['gaps']) in missing)
                        row['hit_gap'] = int(row['learned'] and row['flagged'])
                        row['exists_gap'] = int(any(p['gaps'][j] >= .5 for j in missing))
                else:
                    row['residual'] = -1
                if p['complete']:
                    order.append((idx, sha(json.dumps([name, i]).encode()),
                                  (p['motion'], p['product'], p['confidence'])))
            rows.append(row)
    assert len(rows) == len(previous) == frozen['observations'] and not proposals
    assert frozen['keys'] == sha(json.dumps([(r['dialogue'], r['turn']) for r in rows]).encode())
    for j, arm in enumerate(ARMS):
        for rank, (idx, _, _) in enumerate(sorted(order, key=lambda x:(-x[2][j], x[1])), 1):
            rows[idx][arm+'_rank'] = rank
    return rows


def ranking(rows):
    if not rows:
        return {}
    sizes = len(rows)
    _, ids = np.unique([r['dialogue'] for r in rows], return_inverse=True)
    n = ids.max()+1
    truth = np.array([r['exact'] for r in rows], np.int32)
    orders = [np.argsort([r[a+'_rank'] for r in rows]) for a in ARMS]
    result = dict(n=sizes, outcomes=int(truth.sum()))
    for label, order in zip(ARMS, orders, strict=True):
        cum = truth[order].cumsum()
        result[label+'_cumulative'] = [int(cum[max(1, sizes*p//100)-1]) for p in range(5,101,5)]
    # Reconstruct every ranking in each draw. The duplicate rows within a dialogue
    # receive their resampled multiplicities, including a split row at the cutoff.
    rng = np.random.default_rng(8417)
    out = []
    for _ in range(100):
        sample = rng.integers(n, size=(100,n))
        weight = np.array([np.bincount(s,minlength=n) for s in sample], np.int32)[:,ids]
        quota = (weight.sum(1)[:,None]*np.arange(1,4))//4
        quota = np.maximum(1,quota)
        values = []
        for order in orders:
            w = weight[:, order]
            pos = np.cumsum(w, axis=1, dtype=np.int32)
            counts = (w*truth[order]).cumsum(axis=1, dtype=np.int32)
            at = np.array([p.searchsorted(q) for p,q in zip(pos,quota,strict=True)])
            take = np.take_along_axis(counts,at,1)
            excess = np.take_along_axis(pos,at,1)-quota
            values.append((take-excess*truth[order][at])/quota)
        out.append(np.stack((values[2]-values[1],values[2]-values[0]),axis=1))
    draws = np.concatenate(out)
    for i,p in enumerate((25,50,75)):
        at = max(1,sizes*p//100)
        totals = [int(truth[o[:at]].sum()) for o in orders]
        record = dict(kept=at, correct=totals)
        for j,base in enumerate((1,0)):
            lo, hi = np.quantile(draws[:,j,i], [.025,.975])
            record['learned-'+ARMS[base]] = np.round(
                np.array([(totals[2]-totals[base])/at,lo,hi])*100, 4).tolist()
        result[str(p)] = record
    return result


def analysis(rows):
    x = {k:np.array([r[k] for r in rows]) for k in HEAD}
    names = x['dialogue']
    complete, exact, ready = (x[k].astype(bool) for k in ('complete','exact','ready'))
    local = x['goal'] >= 2
    different = x['residual'] < 0
    wrong = complete & ~exact
    active = x['move'] >= 2
    missing = x['residual'] > 0
    selected = np.stack([complete, ready], axis=1)
    coverage = {}
    for key, use in [('all',complete),('unseen',complete & x['unseen'].astype(bool))]:
        coverage[key] = ranking([row for row, keep in zip(rows,use,strict=True) if keep])
    metrics = {}
    for name, mask in [('exact',exact), ('incorrect',wrong), ('wrong_operation',wrong & different),
                      ('right_operation_wrong_value',wrong & ~different),
                      ('wrong_transaction',wrong & x['transaction'].astype(bool)),
                      ('no_call',complete & (x['goal']==0)), ('departure',complete & (x['goal']==1))]:
        metrics[name] = (mask,selected[:,:,None])
    gates = stats(names, metrics, ('before','after'), ((1,0),))
    hit = np.stack((x['weak'],x['learned']), axis=1)[:,:,None]
    gaps = stats(names, {
        'all': (missing,hit), 'one': (x['residual']==1, hit), 'complete':(missing & complete,hit),
        'one_complete':(complete & (x['residual']==1),hit), 'blocked':(missing & ~complete,hit),
        'unseen':(missing & x['unseen'].astype(bool),hit)}, ('weak','learned'), ((1,0),))
    ds, ix = np.unique(names, return_inverse=True)
    with_call = np.bincount(ix,weights=local)>0
    success = np.where(local[:,None], selected & exact[:,None], (x['move']==x['goal'])[:,None])
    full = np.ones((len(ds),2),bool)
    np.logical_and.at(full,ix,success)
    sequences = stats(ds,{'all':(with_call,full[:,:,None])},('before','after'),((1,0),))
    classified = dict(identified=int(x['hit_gap'].sum()), count_flagged=int(x['flagged'].sum()),
        any_correct=int(x['exists_gap'].sum()), false_on_exact=int(x['flagged'][exact].sum()),
        false_method=int(x['flagged'][different].sum()))
    return dict(observations=len(rows), local=int(local.sum()), selected=int(active.sum()),
                blocked=int((active & ~complete).sum()), coverage=coverage, online=gates,
                residual=gaps, flagged=classified, trajectories=sequences)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--publish', action='store_true')
    p.add_argument('--verify', action='store_true')
    args = p.parse_args()
    file = HERE/'results.json'
    lock = load_json(HERE/'frozen.json')
    assert lock['protocol'] == PLAN
    if not args.verify:
        for s in SPLITS[1:]:
            assert sha((CACHE/(s+'-scores.json')).read_bytes()) == lock['held'][s]['sha256']
    parent = load_json(PREVIOUS/'readers-results.json')
    report = dict(protocol=PLAN, order=ARMS, results={})
    for split in SPLITS[1:]:
        name = 'obligations-'+split
        if args.verify:
            digest = load_json(file)['results'][split]['manifest']
            rows = rows_from(name, digest, HEAD)
        else:
            rows = outcomes(split, parent, lock['held'][split])
            digest = None
            if args.publish:
                digest = publish('toolVSS/'+name+'-v1',HEAD,[tuple(r[k] for k in HEAD) for r in rows])
                assert rows == rows_from(name, digest, HEAD)
        result = analysis(rows)
        result['manifest'] = digest
        report['results'][split] = result
        print(split, result['coverage']['all']['50'], flush=True)
        print('online', {k:v['totals'] for k,v in result['online'].items()})
        print('gaps', {k:(v['n'],v['totals']) for k,v in result['residual'].items()})
        print('flags', result['flagged'], 'sequences', result['trajectories'])
    if args.verify:
        assert json.loads(json.dumps(report)) == load_json(file)
    else:
        (file if args.publish else CACHE/file.name).write_text(json.dumps(report, indent=2)+'\n')
