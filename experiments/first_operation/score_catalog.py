"""Join frozen proposals to the recorded trajectory, then resample complete dialogues."""
import argparse
import json
import numpy as np

from panel import HERE,OUT,PLAN,MODES,POPULATIONS,load,sha,corpus
from pack_catalog import labels
from prefixes import timeline
from frame_score import rows_from
from score import stats
from wirevm.tools.open_catalog import Catalog
from wirevm.tools.discourse import surface
from experiments.e37_planning.export import publish

FIELDS = ('choice','now','transaction','complete','exact','possible','selected','correct','missing','arrives')
HEAD = ('dialogue','turn','entry','call','destination','unseen')+tuple(
    arm+'_'+k for arm in MODES for k in FIELDS)


def literal(value,turns):
    tokens = surface(value)
    if not tokens:
        return False
    for text,_ in turns:
        words = surface(text)
        if any(words[i:i+len(tokens)]==tokens for i in range(len(words)-len(tokens)+1)):
            return True
    return False


def ledger(split,seen):
    schema,ds = corpus(split)
    lib = Catalog(schema)
    moves = iter(load(OUT/(split+'-moves.json')))
    ground = {(n,i):g for n,i,g in load(OUT/(split+'-ground.json'))}
    data = []
    for ordinal,(n,turns) in enumerate(ds):
        calls = {i:turns[i+1][1] for i in range(0,len(turns),2) if turns[i+1][1]}
        for (i,_,_,anchor),(now,goal) in zip(timeline(turns),labels(turns,lib),strict=True):
            when = next((k for k in calls if k>=i),None)
            target = calls[when] if when is not None else None
            assert goal==(lib.indices[target[0]] if target else -100)
            assert now==(when==i)
            row = dict.fromkeys(HEAD,0)
            row.update(dialogue=str(ordinal) if split=='soda' else n,turn=i,entry=int(anchor is None),
                       call=now,destination=goal,unseen=int(bool(target and target[0][0] not in seen)))
            available = ground.pop((n,i),{})
            for arm,(j,act) in zip(MODES,next(moves),strict=True):
                p = arm+'_'
                row[p+'choice'],row[p+'now'] = j,act
                if j<0:
                    assert not act
                    continue
                c = lib.methods[j]
                row[p+'transaction'] = int(c.transactional)
                if anchor and not act:
                    continue
                pick = available[str(j)]
                args = pick['values']
                assert pick['complete']==(set(c.required)<=args.keys())
                assert all(v in pick['available'][k] for k,v in args.items())
                row[p+'complete'] = int(pick['complete'])
                if j!=goal:
                    continue
                expected = target[1]
                assert set(c.required)<=expected.keys()
                row[p+'exact'] = int(now and act and pick['complete'] and args==expected)
                row[p+'possible'] = int(all(v in pick['available'].get(k,()) for k,v in expected.items()))
                if anchor is None and not now:
                    row[p+'selected'] = len(args)
                    row[p+'correct'] = sum(expected.get(k)==v for k,v in args.items())
                    missing = set(c.required)-args.keys()
                    row[p+'missing'] = len(missing)
                    row[p+'arrives'] = sum(not literal(expected[k],turns[:i+1]) and
                                            literal(expected[k],turns[i+2:when+1:2]) for k in missing)
            data.append(row)
    assert not ground and next(moves,None) is None
    return data


def outcomes(data,social):
    x = {k:np.asarray([r[k] for r in data]) for k in HEAD}
    def field(k):
        return np.column_stack([x[m+'_'+k] for m in MODES])
    valid = x['turn']>=0
    entry = x['entry']==1
    call = x['call']==1
    future = x['destination']>=0
    names = x['dialogue']
    method = field('choice')==x['destination'][:,None]
    ready = field('now')==1
    full = ready & (field('complete')==1)
    transaction = field('transaction')==1
    exact = field('exact')==1
    wrong = full & ~exact
    assert np.all(~exact | (full & method & call[:,None] & (field('possible')==1)))
    if social:
        assert not future.any()
        metrics = dict(ready=(valid,ready),proposed=(valid,full),transaction=(valid,transaction & full))
    else:
        first = entry & call
        before = entry & ~call & future
        unseen = x['unseen']==1
        metrics = dict(
            before_method=(before,method),before_unseen=(before & unseen,method),
            before_seen=(before & ~unseen,method),opening=((x['turn']==0)&future,method),
            before_ready=(before,ready),early=(before,full),early_transaction=(before,full & transaction),
            first_method=(first,method),first_ready=(first,ready),first_timed_method=(first,method & ready),
            first_available=(first,method & (field('possible')==1)),
            first_possible_now=(first,method & ready & (field('possible')==1)),
            first_exact=(first,exact),first_wrong=(first,wrong),first_unseen_exact=(first & unseen,exact),
            later_method=(~entry & call,method),later_exact=(~entry & call,exact),later_wrong=(~entry,wrong),
            all_exact=(call,exact),all_wrong=(valid,wrong),all_transaction_wrong=(valid,wrong & transaction),
            no_call=(~call,full),unseen_exact=(call & unseen,exact))
    report = stats(names,{k:(s,v[:,:,None]) for k,(s,v) in metrics.items()},MODES,((1,0),))
    if social:
        return report
    ds,ix = np.unique(names,return_inverse=True)
    used = np.bincount(ix,weights=first)>0
    seq = np.ones((len(ds),2),bool)
    np.logical_and.at(seq,ix,~entry[:,None] | np.where(call[:,None],exact,~full))
    report.update(stats(ds,dict(clean_first=(used,seq[:,:,None])),MODES,((1,0),)))
    report['partial'] = {}
    for j,m in enumerate(MODES):
        same = method[:,j] & before
        report['partial'][m] = dict(turns=int(same.sum()),**{
            k:int(field(k)[same,j].sum()) for k in ('selected','correct','missing','arrives')},
            any_incorrect=int((same & (field('selected')[:,j]>field('correct')[:,j])).sum()),
            any_missing=int((same & (field('missing')[:,j]>0)).sum()))
    return report


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    path = HERE/'results.json'
    frozen = load(HERE/'frozen.json')
    assert frozen['protocol']==PLAN and frozen['models']=={k:v['sha256'] for k,v in load(HERE/'fit.json')['fits'].items()}
    if not check:
        for s in POPULATIONS:
            assert sha((OUT/(s+'-moves.json')).read_bytes())==frozen['moves'][s]
            assert sha((OUT/(s+'-ground.json')).read_bytes())==frozen['ground'][s]['sha256']
        seen = {v['service_name'] for v in corpus('train')[0]}
    info = dict(protocol=PLAN,modes=list(MODES),results={})
    for s in POPULATIONS:
        tag = 'first-operation-'+s
        if check:
            digest = load(path)['results'][s]['manifest']
            rows = rows_from(tag,digest,HEAD)
        else:
            rows = ledger(s,seen)
            digest = publish('toolVSS/'+tag+'-v1',HEAD,[tuple(row[k] for k in HEAD) for row in rows])
            assert rows_from(tag,digest,HEAD)==rows
        result = outcomes(rows,s=='soda')
        result['manifest'] = digest
        info['results'][s] = result
        print(s,result.get('before_method',result.get('proposed')),result.get('clean_first'),flush=True)
    if check:
        assert info==load(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
