"""Grade the sealed paired replays and verify each previously reported component."""
import argparse
import json
from collections import Counter
from itertools import groupby

from combine_observed import HERE, STORE, PLAN, ARMS, names, pack, q
from hidden import HEAD, PARENT, rows_from, publish
from measure import paired
from score_focus import summary

HEADER = ('dialogue', 'turn') + tuple(k+'_'+a for k in ('visible','move','hidden') for a in ARMS)


def build(split, ref, meta):
    blob = (STORE/(split+'-integration.json')).read_bytes()
    assert q.sha(blob) == meta['sha256']
    if split == 'soda':
        schema, ds, _ = q.data(split)
    else:
        schema, series = q.source(split)
        ds = dict(series)
    assert q.sha(json.dumps(list(ds)).encode()) == meta['order']
    tx = {c.name: c.transactional for c in q.contracts(schema)}
    old = iter(ref)
    for i, ((uid, turns), steps) in enumerate(zip(ds.items(), json.loads(blob), strict=True)):
        name = str(i) if split == 'soda' else uid
        assert len(steps)*2 == len(turns)
        for j, (shown, shadow) in enumerate(steps):
            r = next(old)
            assert (name, 2*j) == (r['dialogue'], r['turn'])
            call = turns[2*j+1][1]
            def code(action):
                if not action:
                    return 0
                method, args = tuple(action[0]), action[1]
                return 1 + int(bool(call) and (method,args)==call[:2]) + 2*int(tx[method])
            if j == 0:
                assert shown == shadow
            visible = [code(a) for a,_ in shown]
            move = [-1 if r['opening'] else k for _,k in shown]
            masked = [-1]*len(ARMS) if shadow is None else [code(a) for a,_ in shadow]
            yield name, 2*j, *visible, *move, *masked
    assert next(old, None) is None


def overlap(ref, rows, totals):
    success, wrong = [], []
    multiple, errors_by_timing = Counter(), Counter()
    for _, path in groupby(zip(ref, rows, strict=True), key=lambda r: r[0]['dialogue']):
        live = [1]*len(ARMS)
        errors = [0]*len(ARMS)
        required = 0
        for r, s in path:
            required += bool(r['target'])
            for j, a in enumerate(ARMS):
                if not live[j]:
                    continue
                v = s['hidden_'+a]
                assert 0 <= v <= 4
                errors[j] = int(v in (1,3))
                if a == 'together' and errors[j]:
                    kind = 'transaction' if v == 3 else 'read'
                    errors_by_timing[kind + ('_call_due' if r['target'] else '_no_call_due')] += 1
                live[j] = int(v in (2,4) if r['target'] else v == 0)
        success.append(live)
        wrong.append(errors)
        if required > 1:
            multiple[''.join(map(str,live))] += 1
    assert sum(errors_by_timing.values()) == totals['hidden_wrong']['totals'][-1]
    assert sum(n for k,n in errors_by_timing.items() if k.startswith('transaction')) == totals['hidden_tx']['totals'][-1]
    assert sum(multiple.values()) == totals['hidden_multiple']['n']
    assert [sum(n for mask,n in multiple.items() if mask[j]=='1') for j in range(len(ARMS))] == totals['hidden_multiple']['totals']
    result = {}
    for k, series in (('hidden',success), ('hidden_wrong',wrong)):
        assert [sum(col) for col in zip(*series)] == totals[k]['totals']
        masks = Counter(''.join(map(str,row)) for row in series)
        result[k] = dict(patterns=masks,
                         new_only=masks['0001'],
                         either_component=sum((b or c) for a,b,c,d in series),
                         missed_from_components=sum((b or c) and not d for a,b,c,d in series),
                         versus_early=paired([d-b for a,b,c,d in series]),
                         versus_observed=paired([d-c for a,b,c,d in series]))
    result['multiple_call_patterns'] = multiple
    result['combined_errors_by_timing'] = errors_by_timing
    return result


def validate(split, rows, ref):
    stats = summary(split, ref, rows, arms=ARMS)
    prior = q.load(HERE/'results.json')[split]
    early = q.load(HERE.parent/'combined_evidence/results.json')[split]
    for key, stat in stats.items():
        v = stat['totals']
        assert [v[0], v[2]] == prior[key]['totals'], (split, key, v)
        alias = 'hidden_transaction' if key == 'hidden_tx' else key
        if alias in early:
            assert v[:2] == early[alias]['totals'][:2], (split, key, v)
    if split != 'soda':
        stats['overlap'] = overlap(ref,rows,stats)
    return stats


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify', action='store_true')
    check = cli.parse_args().verify
    frozen = HERE/'integration-frozen.json'
    book = q.load(frozen)
    assert book['protocol'] == PLAN and book['arms'] == list(ARMS)
    assert book['fit'] == q.sha((HERE/'fit.json').read_bytes())
    assert book['views'] == q.sha((names.HERE/'views.json').read_bytes())
    path = HERE/'integration-results.json'
    obj = dict(protocol=PLAN, arms=list(ARMS), frozen=q.sha(frozen.read_bytes()))
    for split in pack.SPLITS:
        ref = rows_from('joint-transition-'+split,q.load(PARENT/'results.json')[split]['manifest'],HEAD)
        tag = 'observed-integration-'+split
        if check:
            digest = q.load(path)[split]['manifest']
        else:
            raw = list(build(split,ref,book[split]))
            validate(split,[dict(zip(HEADER,x,strict=True)) for x in raw],ref)
            digest = publish('toolVSS/'+tag+'-v1',HEADER,raw)
        rows = rows_from(tag,digest,HEADER)
        stats = validate(split,rows,ref)
        obj[split] = dict(stats, manifest=digest)
        print(split,{k:x['totals'] for k,x in stats.items() if 'totals' in x},flush=True)
    if check:
        assert q.load(path) == obj
    else:
        path.write_text(json.dumps(obj,indent=2)+'\n')
