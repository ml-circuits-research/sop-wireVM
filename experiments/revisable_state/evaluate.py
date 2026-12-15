"""Join the two frozen snapshots to the observed calls and evaluate complete operations."""
import argparse
import json
import numpy as np

from evidence import HERE, OUT, PLAN, load, sha, source, SPLITS
from partition import HERE as PRIOR
from score_choices import HEAD as OLD
from measure_obligations import HEAD as INFO
from freeze_addresses import parent
from frame_score import rows_from
from score import stats
from wirevm.tools.discourse import contracts
from experiments.e37_planning.export import publish

ARMS = ('previous','locked','free')
PAIRS = ((2,1),(2,0),(1,0))
HEAD = tuple(('dialogue turn goal move transaction unseen previous_full previous_exact previous_possible '
              'locked_full locked_exact locked_possible free_full free_exact free_possible '
              'replaced dropped drop_required').split())


def ledger(split):
    previous = load(PRIOR/'results.json')['results'][split]
    earlier = load(HERE.parent/'obligations/results.json')['results'][split]
    rows = rows_from('operation-choice-'+split,previous['manifest'],OLD)
    info = rows_from('obligations-'+split,earlier['manifest'],INFO)
    typed = parent(split)
    choices = {tuple(r['key']):r for r in load(OUT/(split+'.json'))}
    assert choices.keys()==typed.keys()
    schema,ds = source(split)
    methods = {c.name:c for c in contracts(schema)}
    ds = dict(ds)
    data = []
    for prev,turn in zip(rows,info,strict=True):
        assert all(prev[k]==turn[k] for k in HEAD[:5])
        key = n,i = prev['dialogue'],prev['turn']
        row = dict.fromkeys(HEAD,0)
        row.update({k:turn[k] for k in HEAD[:6]})
        row.update(previous_full=prev['chosen_full'],previous_exact=prev['chosen_exact'],
                   previous_possible=prev['possible'])
        data.append(row)
        if key not in choices:
            assert row['move']<2
            continue
        pick = choices.pop(key)
        assert pick['unseen']==turn['unseen'] and pick['method']==typed[key]['method']
        c = methods[tuple(pick['method'])]
        base = typed[key]['values']
        call = ds[n][i+1][1]
        same = bool(call and call[0]==c.name)
        assert same==(row['goal']==row['move'])
        expected = call[1] if same else {}
        available = pick['choices']
        assert set(available)==set(c.required+c.optional)
        assert base.items()<=pick['locked']['values'].items()
        row['free_possible'] = int(same and all(v in available[k] for k,v in expected.items()))
        row['locked_possible'] = int(row['free_possible'] and base.items()<=expected.items())
        for mode in ('locked','free'):
            record = pick[mode]
            args = record['values']
            assert all(v in available[k] for k,v in args.items())
            assert record['complete']==(set(c.required)<=args.keys())
            row[mode+'_full'] = int(record['complete'])
            row[mode+'_exact'] = int(record['complete'] and same and args==expected)
        args = pick['free']['values']
        row['replaced'] = sum(k in args and v!=args[k] for k,v in base.items())
        row['dropped'] = len(base.keys()-args.keys())
        row['drop_required'] = len((base.keys()-args.keys()) & set(c.required))
    assert not choices
    return data


def outcomes(data):
    x = {k:np.array([row[k] for row in data]) for k in HEAD}
    names,goal,move = x['dialogue'],x['goal'],x['move']
    local,all_ = goal>=2,goal>=0
    def flags(key):
        return np.column_stack([x[a+'_'+key] for a in ARMS]).astype(bool)
    full,good,possible = (flags(k) for k in ('full','exact','possible'))
    wrong = full & ~good
    net = good.astype(int)-wrong
    assert np.all(~good | (possible & full)) and np.all(~possible | local[:,None])
    assert np.all(~possible[:,:2] | possible[:,2,None])
    assert np.all(~full[:,2] | full[:,1])
    unseen = x['unseen'].astype(bool)
    metrics = dict(exact=(local,good),possible=(local,possible),wrong=(all_,wrong),net=(all_,net),
                   wrong_transaction=(all_,wrong & x['transaction'][:,None].astype(bool)),
                   stay=(goal==0,wrong),departure=(goal==1,wrong),
                   unseen_exact=(local & unseen,good),unseen_wrong=(unseen,wrong),unseen_net=(unseen,net),
                   seen_exact=(local & ~unseen,good),seen_wrong=(~unseen,wrong))
    report = stats(names,{k:(s,v[:,:,None]) for k,(s,v) in metrics.items()},ARMS,PAIRS)
    ds,ix = np.unique(names,return_inverse=True)
    used = np.bincount(ix,weights=local)>0
    seq = np.ones((len(ds),len(ARMS)),bool)
    np.logical_and.at(seq,ix,np.where(local[:,None],good,(move==goal)[:,None]))
    report.update(stats(ds,dict(sequence=(used,seq[:,:,None])),ARMS,PAIRS))
    for name,matrix in [('exact',good),('wrong',wrong),('sequence',seq[used])]:
        report[name]['changes'] = {ARMS[a]+'-'+ARMS[b]:dict(
            gained=int((matrix[:,a]&~matrix[:,b]).sum()),lost=int((matrix[:,b]&~matrix[:,a]).sum()))
            for a,b in PAIRS}
    changed = x['replaced']>0
    removed = x['dropped']>0
    assert np.all((changed | removed) | ((full[:,1]==full[:,2]) & (good[:,1]==good[:,2])))
    report['revision'] = {}
    for name,mask in [('replace',changed & ~removed),('drop',removed & ~changed),('both',changed & removed)]:
        report['revision'][name] = dict(decisions=int(mask.sum()),required_removed=int((mask & (x['drop_required']>0)).sum()),
            gained=int((mask & good[:,2] & ~good[:,1]).sum()),lost=int((mask & ~good[:,2] & good[:,1]).sum()),
            wrong_prevented_by_abstention=int((mask & wrong[:,1] & ~full[:,2]).sum()))
    return report


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    path = HERE/'results.json'
    frozen = load(HERE/'frozen.json')
    assert frozen['protocol']==PLAN and frozen['weights']==load(HERE/'fit.json')['sha256']
    if not check:
        for s in SPLITS[1:]:
            assert sha((OUT/(s+'.json')).read_bytes())==frozen['held'][s]['sha256']
    info = dict(protocol=PLAN,arms=list(ARMS),results={})
    for split in SPLITS[1:]:
        tag = 'revisable-state-'+split
        if check:
            digest = load(path)['results'][split]['manifest']
            data = rows_from(tag,digest,HEAD)
        else:
            data = ledger(split)
            digest = publish('toolVSS/'+tag+'-v1',HEAD,[tuple(row[k] for k in HEAD) for row in data])
            assert rows_from(tag,digest,HEAD)==data
        result = outcomes(data)
        print(split,result['exact'],result['wrong'],result['net'],flush=True)
        result['manifest'] = digest
        info['results'][split] = result
    if check:
        assert info==load(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
