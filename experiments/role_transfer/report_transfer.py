"""Compare two frozen action sets at identical steps of every dialogue."""
import argparse
import json

import numpy as np
from freeze_transfer import HERE, OUT, CACHE, SPLITS, load_json, PLAN, sha, source
from prefixes import timeline
from frame_score import rows_from
from measure_obligations import HEAD as PRIOR
from experiments.e37_planning.export import publish
from score import stats

REFERENCE = HERE.parent/'obligations'
HEAD = tuple('dialogue turn move goal transaction complete ready exact expanded retained matched '
             'right wrong unsolicited other_hole'.split())


def read(path, digest):
    data = path.read_bytes()
    assert sha(data) == digest
    return {tuple(r['key']):r for r in json.loads(data)}


def score(split, lock):
    raw = load_json(REFERENCE/'results.json')['results'][split]
    rows = rows_from('obligations-'+split, raw['manifest'], PRIOR)
    original = load_json(REFERENCE/'frozen.json')['held'][split]
    assert original['keys'] == lock['keys']
    old = read(CACHE/(split+'-scores.json'), original['sha256'])
    new = read(OUT/(split+'.json'), lock['sha256'])
    assert set(new) == set(old)
    _, dialogues = source(split)
    data = []
    for name, turns in dialogues:
        for i,_,_,anchor in timeline(turns):
            if not anchor:
                continue
            key = (name,i)
            parent = rows[len(data)]
            assert (parent['dialogue'],parent['turn']) == key
            row = {k:parent[k] if k in PRIOR else 0 for k in HEAD}
            if key in new:
                p, q = old.pop(key), new.pop(key)
                assert p['method'] == q['method']
                assert p['complete'] == bool(row['complete'])
                assert (p['confidence'] >= .5) == bool(row['ready'])
                same = row['move'] == row['goal']
                call = turns[i+1][1]
                if same:
                    assert call[0] == tuple(p['method'])
                args = call[1] if same else None
                assert (p['complete'] and args == p['values']) == bool(row['exact'])
                row.update(expanded=int(q['complete']),retained=int(q['ready']),
                           matched=int(q['complete'] and args == q['values']))
                for k in q['sources']:
                    if k not in (args or {}):
                        row['unsolicited'] += 1
                    elif args[k] == q['values'][k]:
                        row['right'] += 1
                    else:
                        row['wrong'] += 1
                row['other_hole'] = int(row['right'] > 0 and not q['complete'])
                if not q['sources']:
                    assert q['values'] == p['values']
            else:
                assert row['move'] < 2
            data.append(row)
    assert len(data) == len(rows) and not new
    return data


def analysis(data):
    x = {k:np.array([r[k] for r in data]) for k in HEAD}
    names, goal, move = x['dialogue'], x['goal'], x['move']
    local = goal >= 2
    full = np.column_stack((x['complete'], x['expanded'])).astype(bool)
    kept = np.column_stack((x['ready'], x['retained'])).astype(bool)
    exact = np.column_stack((x['exact'], x['matched'])).astype(bool)
    assert np.all(~exact | full) and np.all(~kept | full)
    ds, ix = np.unique(names, return_inverse=True)
    with_call = np.bincount(ix,weights=local)>0
    out = {}
    for mode, use in [('raw',full),('checked',kept)]:
        good, wrong = use & exact, use & ~exact
        success = np.where(local[:,None], good, (move==goal)[:,None])
        ok = np.ones((len(ds),2),bool)
        np.logical_and.at(ok,ix,success)
        all_ = goal>=0
        measures = dict(exact=(local,good), wrong=(all_,wrong), offered=(all_,use),
                        stay=(goal==0,wrong), departure=(goal==1,wrong),
                        wrong_transaction=(all_,wrong & x['transaction'][:,None].astype(bool)))
        metrics = stats(names,{k:(subset,events[:,:,None]) for k,(subset,events) in measures.items()},
                        ('prior','transfer'), ((1,0),))
        metrics.update(stats(ds,{'trajectory':(with_call,ok[:,:,None])},('prior','transfer'),((1,0),)))
        for label, matrix in [('exact',good),('wrong',wrong),('trajectory',ok)]:
            metrics[label]['new'] = int((matrix[:,1] & ~matrix[:,0]).sum())
            metrics[label]['lost'] = int((~matrix[:,1] & matrix[:,0]).sum())
        out[mode] = metrics
    transfers = {}
    for label, mask in [('all',goal>=0),('raw',full[:,1]),('checked',kept[:,1])]:
        transfers[label] = {k:int(x[k][mask].sum()) for k in ('right','wrong','unsolicited','other_hole')}
        transfers[label]['proposals_with_transfers'] = int(((x['right']+x['wrong']+x['unsolicited']>0)&mask).sum())
    out['assignments'] = transfers
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    cli = parser.parse_args()
    locked = load_json(HERE/'frozen.json')
    assert locked['protocol'] == PLAN
    path = HERE/'results.json'
    info = dict(protocol=PLAN, order=['prior','transfer'], results={})
    for split in SPLITS[1:]:
        tag = 'role-transfer-'+split
        if cli.verify:
            digest = load_json(path)['results'][split]['manifest']
            data = rows_from(tag,digest,HEAD)
        else:
            data = score(split, locked['held'][split])
            digest = publish('toolVSS/'+tag+'-v1', HEAD, [tuple(r[k] for k in HEAD) for r in data])
            assert data == rows_from(tag,digest,HEAD)
        report = analysis(data)
        print(split, report['assignments'],flush=True)
        for mode in ('raw','checked'):
            print(mode,{k:v['totals'] for k,v in report[mode].items()})
            print(report[mode]['exact'])
        report['manifest'] = digest
        info['results'][split] = report
    if cli.verify:
        assert info == load_json(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
