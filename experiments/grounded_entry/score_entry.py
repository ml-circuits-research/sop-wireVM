"""Score fixed user evidence on all prefixes and along paths ending on first disagreement."""
import argparse
import json
import numpy as np

from freeze_entry import HERE,OUT,load,sha,PLAN,MODEL,WEIGHTS,SPLITS,ARMS,source
from frame_score import rows_from
from prefixes import label
from score import stats
from wirevm.tools.trajectory import coordinates
from experiments.e37_planning.export import publish

PREVIOUS = HERE.parent/'argument_sources'
KEY = ('dialogue','turn','opening','first','unseen','goal','move','call','transaction')
NAMES = ARMS+('shifted',)
HEAD = KEY+tuple(a+'_'+k for a in NAMES for k in ('full','exact','add','right'))
PAIRS = ((3,0),(1,0),(2,0),(4,0),(4,3),(3,5))


def ledger(split,seen):
    raw = (OUT/(split+'.json')).read_bytes()
    frozen = load(HERE/'frozen.json')
    assert frozen[split]['sha256']==sha(raw)
    schema,series = source('test' if split=='soda' else split)
    menu = coordinates(schema)
    methods = {c.name:c for cs in menu.values() for c in cs}
    ds = dict(series)
    result = []
    for ordinal,(name,rows) in enumerate(json.loads(raw)):
        prior = None
        for j,row in enumerate(rows):
            i = j*2
            target = ds[name][i+1][1] if split!='soda' else None
            current = methods.get(tuple(row.get('method',())))
            move = row['move']
            assert (move==-1)==(prior is None)
            goal = label(menu[prior],target) if prior else -1
            if move>=2:
                assert current==menu[prior][move-2]
            if move==1 and current:
                assert current.service!=prior
            if move==0:
                assert current is None
            seen_now = int(bool(target and target[0][0] not in seen))
            common = [name if split!='soda' else str(ordinal),i,int(not prior),int(not prior and bool(target)),
                      seen_now,goal,move,int(bool(target)),int(bool(current and current.transactional))]
            if target:
                prior = target[0][0]
            if current is None:
                result.append(tuple(common+[0]*(4*len(NAMES))))
                continue
            correct = bool(target and target[0]==current.name)
            expected = target[1] if correct else {}
            base = row['base']
            clock,names,stable = row['calendar'],row['names'],row['stable']
            assert not clock.keys() & (names.keys()|stable.keys())
            assert all(0<=step<=i and step%2==0 and lo<hi for k in ('calendar','names','stable','shifted')
                       for v,source_,step,lo,hi in row[k].values())
            for extra in ({},clock,names,clock|names,clock|stable,row['shifted']|names):
                assert not extra.keys() & base.keys()
                values = {k:w[0] for k,w in extra.items()}
                args = base|values
                assert args.keys()<=set(current.required+current.optional)
                full = set(current.required)<=args.keys()
                common.extend([int(full),int(full and correct and args==expected),len(values),
                               sum(v==expected.get(k) for k,v in values.items())])
            result.append(tuple(common))
    return result


def matrices(data):
    x = {k:np.array([r[k] for r in data]) for k in HEAD}
    fields = {k:np.column_stack([x[a+'_'+k] for a in NAMES]) for k in ('full','exact','add','right')}
    return x,fields


def outcomes(data,split):
    x,m = matrices(data)
    full,correct = m['full'].astype(bool),m['exact'].astype(bool)
    assert np.all(~correct | full) and np.all(~full[:,0,None] | full)
    bad = full & ~correct
    emitted = full.sum(0).tolist()
    if split=='soda':
        assert emitted[0]==47
        return dict(n=len(data),proposals=emitted,transactional=full[x['transaction']==1].sum(0).tolist())
    names = x['dialogue']
    obs = x['call'].astype(bool)
    opens = x['opening'].astype(bool)
    first = x['first'].astype(bool)
    local = x['goal']>=2
    act = x['move']>=2
    all_ = x['turn']>=0
    mismatch = np.where(obs[:,None],~correct,full)
    # After the first disagreement the following data are used only for conditional metrics.
    uid,ix = np.unique(names,return_inverse=True)
    visited = np.ones_like(full)
    for i in range(1,len(data)):
        if ix[i]==ix[i-1]:
            assert x['turn'][i]==x['turn'][i-1]+2
            visited[i] = visited[i-1] & ~mismatch[i-1]
    admitted = visited & correct
    def reduce(conditions):
        z = np.ones((len(uid),len(NAMES)),bool)
        np.logical_and.at(z,ix,conditions)
        return z
    assert first.sum()==len(uid) and np.all(np.bincount(ix,weights=first)==1)
    paths = reduce(~mismatch)
    used = np.bincount(ix,weights=local)>0
    multi = np.bincount(ix,weights=obs)>1
    seq = reduce(np.where(local[:,None],correct,(x['goal']==x['move'])[:,None]))
    entry = reduce(~first[:,None] | admitted)
    unseen = np.bincount(ix,weights=first*x['unseen'])>0
    assert np.all(~paths | entry)
    by_turn = dict(local_exact=(local,correct),local_wrong=(~opens,bad & act[:,None]),
                   wrong_all=(all_,bad),wrong_transaction=(all_,bad & x['transaction'][:,None].astype(bool)),
                   error_opening=(opens,bad),premature=(opens & ~obs,full),replayed=(obs,admitted))
    by_path = dict(complete=(uid==uid,paths),multiple=(multi,paths),sequence=(used,seq),
                   entry=(uid==uid,entry),unseen_entry=(unseen,entry),unseen_path=(unseen,paths))
    report = {}
    for keys,values in [(uid,by_path),(names,by_turn)]:
        report.update(stats(keys,{k:(use,z[:,:,None]) for k,(use,z) in values.items()},NAMES,PAIRS))
        for k,(use,z) in values.items():
            report[k]['totals'] = [int(v[0]) for v in report[k]['totals']]
            report[k]['gained'] = (z[use]&~z[use,0,None]).sum(0).tolist()
            report[k]['lost'] = (~z[use]&z[use,0,None]).sum(0).tolist()
    report['evidence'] = {}
    for k,mask in [('all',all_),('entry',first),('before',opens & ~obs),('after',~opens)]:
        report['evidence'][k] = {col:m[col][mask].sum(0).tolist() for col in ('add','right')}
    prior = load(PREVIOUS/'results.json')[split]
    path = load(PREVIOUS/'path.json')[split]
    for a,b in [('local_exact','exact'),('local_wrong','wrong'),('sequence','sequence')]:
        assert report[a]['totals'][0]==prior[b]['totals'][1][0] and report[a]['n']==prior[b]['n']
    for a,b in [('complete','all'),('multiple','multiple')]:
        assert report[a]['totals'][0]==path[b]['totals'][1][0]
    assert report['entry']['totals'][0]==path['first'][1] and report['replayed']['totals'][0]==path['matched'][1]
    # Independent parity for every previously recorded path.
    old = rows_from('operation-path-'+split,path['manifest'],('dialogue','joint_through','joint_replayed'))
    lengths = np.bincount(ix,weights=visited[:,0] & ~mismatch[:,0])
    successes = np.bincount(ix,weights=admitted[:,0])
    assert [(a['dialogue'],a['joint_through'],a['joint_replayed']) for a in old]==list(zip(uid,lengths,successes))
    return report


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    path = HERE/'results.json'
    inputs = load(HERE/'frozen.json')
    assert inputs['protocol']==PLAN and inputs['table']==sha(MODEL.read_bytes())
    assert inputs['weights']==sha(WEIGHTS.read_bytes()) and inputs['arms']==list(ARMS)
    metadata = dict(protocol=PLAN,arms=list(NAMES))
    seen = None if check else {s['service_name'] for s in source('train')[0]}
    for split in SPLITS:
        tag = 'grounded-entry-'+split
        if check:
            digest = load(path)[split]['manifest']
            rows = rows_from(tag,digest,HEAD)
        else:
            data = ledger(split,seen)
            rows = [dict(zip(HEAD,r,strict=True)) for r in data]
        result = outcomes(rows,split)
        print(split,{k:v.get('totals') if isinstance(v,dict) else v for k,v in result.items()},flush=True)
        if not check:
            digest = publish('toolVSS/'+tag+'-v1',HEAD,data)
            assert rows==rows_from(tag,digest,HEAD)
        result['manifest'] = digest
        metadata[split] = result
    if check:
        assert load(path)==metadata
    else:
        path.write_text(json.dumps(metadata,indent=2)+'\n')
