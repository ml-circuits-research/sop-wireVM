"""After freezing both runs, evaluate the action and the named roles in each world."""
import argparse
import json
import numpy as np

from build import HERE, OUT, PLAN, SPLITS, sha, load, source, change
from run import MODES
from frame_score import rows_from
from score import stats
from experiments.e37_planning.export import publish
from evaluate import HEAD as PREVIOUS
from evidence import HERE as REVISION, OUT as SNAPSHOT

KINDS = ('natural','dependent','independent','none')
METRICS = ('method','exact','whole_available','offered','wrong','named_available','named_correct')
HEAD = ('dialogue','turn','kind','argument','result','parity')+tuple(
    mode+'_'+end+'_'+key for mode in MODES for end in ('a','b') for key in METRICS)


def earlier(split):
    ref = load(REVISION/'results.json')['results'][split]
    rows = rows_from('revisable-state-'+split,ref['manifest'],PREVIOUS)
    old = SNAPSHOT/(split+'.json')
    assert sha(old.read_bytes())==load(REVISION/'frozen.json')['held'][split]['sha256']
    predictions = {tuple(p['key']):p['free'] for p in load(old)}
    return {(r['dialogue'],r['turn']):(r['move'],predictions.get((r['dialogue'],r['turn']))) for r in rows}


def ledger(split):
    ds = dict(source(split)[1])
    previous = earlier(split)
    panel = load(OUT/(split+'-panel.json'))
    outputs = load(OUT/(split+'-predictions.json'))
    rows = []
    for item,(a,b) in zip(panel,outputs,strict=True):
        kind = item['kind']
        n,i = item['left']
        first = ds[n][i+1][1]
        origin = item.get('origins',[])
        method,args = (first[0],first[1]) if first else (None,{})
        old_move,old_assignments = previous[n,i]
        full = a['full']
        parity = (full['move']==old_move and (not old_assignments or
                  (old_assignments['complete']==full['complete'] and old_assignments['values']==full['values'])))
        row = dict(dialogue=n,turn=i,kind=KINDS.index(kind),argument=int('arg' in origin),
                   result=int('result' in origin),parity=int(parity))
        named = set()
        if kind=='natural':
            m,j = item['right']
            second = ds[m][j+1][1]
            assert method==second[0] and args!=second[1]
            after = second[1]
        else:
            old,new = item['old'],item['new']
            named = {k for k,v in args.items() if v==old}
            after = change(args,old,new)
            assert (kind=='none')==(first is None)
            assert (args!=after)==(kind=='dependent')
            assert a['last']==b['last']
        for end,obs,expected in [('a',a,args),('b',b,after)]:
            for mode,pred in obs.items():
                same = pred['move']==0 if not first else tuple(pred['method'] or ())==method
                proposed = pred['complete']
                good = bool(same and (not first or (proposed and pred['values']==expected)))
                present = lambda k:expected[k] in pred['candidates'].get(k,())
                metrics = (same,good,bool(first and same and all(map(present,expected))),
                           proposed,proposed and not good,
                           bool(named and same and all(map(present,named))),
                           bool(named and same and all(pred['values'].get(k)==expected[k] for k in named)))
                for key,v in zip(METRICS,metrics,strict=True):
                    row[mode+'_'+end+'_'+key] = int(v)
        rows.append(row)
    return rows


def outcomes(rows):
    record = {}
    for i,kind in enumerate(KINDS):
        data = [r for r in rows if r['kind']==i]
        names = np.array([r['dialogue'] for r in data])
        assert len(names)==len(set(names))
        def matrix(k,side):
            return np.array([[r[m+'_'+side+'_'+k] for m in MODES] for r in data],bool)
        all_ = np.ones(len(data),bool)
        a,b = (matrix('exact',s) for s in ('a','b'))
        m = dict(both=(all_,a & b),original=(all_,a),alternate=(all_,b),
                 lost=(all_,a & ~b),gained=(all_,b & ~a),
                 both_directions=(all_,matrix('method','a') & matrix('method','b')),
                 either_wrong=(all_,matrix('wrong','a') | matrix('wrong','b')),
                 original_wrong=(all_,matrix('wrong','a')),alternate_wrong=(all_,matrix('wrong','b')))
        if kind!='none':
            m['both_available'] = (all_,matrix('whole_available','a') & matrix('whole_available','b'))
        if kind=='dependent':
            m['names_available'] = (all_,matrix('named_available','a')&matrix('named_available','b'))
            m['names_correct'] = (all_,matrix('named_correct','a')&matrix('named_correct','b'))
            assert not (a[:,0]&b[:,0]).any()
            prior = np.array([r['argument'] for r in data],bool)
            m['prior_call'] = (prior,a&b)
            m['result_only'] = (~prior,a&b)
        result = stats(names,{k:(use,v[:,:,None]) for k,(use,v) in m.items()},MODES,((2,1),(2,0),(1,0)))
        result['original_disagreements'] = sum(1-r['parity'] for r in data)
        record[kind] = result
    return record


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    frozen = load(HERE/'frozen.json')
    assert frozen['protocol']==PLAN
    if not check:
        for s in SPLITS[1:]:
            for tag in ('panel','predictions'):
                assert sha((OUT/(s+'-'+tag+'.json')).read_bytes())==frozen['splits'][s][tag]
    path = HERE/'results.json'
    report = dict(protocol=PLAN,modes=list(MODES),kinds=list(KINDS),splits={})
    for split in SPLITS[1:]:
        tag = 'paired-histories-'+split
        if check:
            digest = load(path)['splits'][split]['manifest']
            rows = rows_from(tag,digest,HEAD)
        else:
            rows = ledger(split)
            digest = publish('toolVSS/'+tag+'-v1',HEAD,[tuple(row[k] for k in HEAD) for row in rows])
            assert rows_from(tag,digest,HEAD)==rows
        result = outcomes(rows)
        for k,r in result.items():
            print(split,k,r['both'],r['original_disagreements'],flush=True)
        report['splits'][split] = dict(manifest=digest,results=result)
    if check:
        assert report==load(path)
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
