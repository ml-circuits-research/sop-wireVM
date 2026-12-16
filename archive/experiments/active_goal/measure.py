"""Score conditional continuity and the tradeoff in actual question nominations."""
import argparse
import json
import numpy as np

from background import HERE,OUT,PLAN,sha
from paths import PREVIOUS,load,corpus
from score_value import HEAD as PARENT,columns,rows_from,publish,stats
from wirevm.tools.open_catalog import Catalog
from learn import HELD,VIEWS

ARMS = ('product','current','history')
HEAD = tuple('dialogue turn primary call hit repeat wrong same_service contrast pair ending'.split())+tuple(
    v+'_'+k for v in ('native','exchange','background','final') for k in ('ask',*VIEWS))


def frozen(split,fit,alternate):
    raw = OUT/(split+'-membership.npz')
    meta = fit['held'][split]
    assert sha(raw.read_bytes())==meta['sha256']
    with np.load(raw,allow_pickle=False) as z:
        signals = dict(z)
    questions = {}
    if split!='soda':
        path = OUT/(split+'-questions.npz')
        assert alternate[split]['panel']==meta['panel']
        assert alternate[split]['sha256']==sha(path.read_bytes())
        with np.load(path,allow_pickle=False) as z:
            questions = dict(z)
    return signals,questions


def ledger(split,panels):
    scores,questions = panels
    digest = load(PREVIOUS/'results.json')['results'][split]['manifest']
    old = rows_from('question-value-'+split,digest,PARENT)
    methods,roles,_,proposals = columns(old,'live')
    schema,ds = corpus(split)
    services = [m.service for m in Catalog(schema).methods]
    load_services = sorted(set(services))
    assert len(old)==len(scores['native'])
    if split!='soda':
        at_end = {n:j for j,(n,_) in enumerate((n,t) for n,t in ds if not t[-1][1])}
        assert len(at_end)==len(scores['final'])
        pairs = {int(k):j for j,k in enumerate(scores['pairs'].flatten())}
    data = []
    for i,p in enumerate(old):
        row = dict.fromkeys(HEAD,0)
        row.update({k:p[k] for k in ('dialogue','turn','primary','call')})
        def add(view,j):
            row[view+'_ask'] = int(proposals[j,1] if view=='native' else questions[view][j])
            for name,v in zip(VIEWS,scores[view][j],strict=True):
                assert np.isfinite(v)
                row[view+'_'+name] = int(v.view(np.int32))
        add('native',i)
        if split!='soda':
            same = methods[i]==p['goal']
            if methods[i]>=0:
                row['same_service'] = int(services[methods[i]]==services[p['goal']])
                row['contrast'] = int(services[methods[i]]==load_services[p['control']-1])
            row['wrong'] = int(not same)
            if same and roles[i]>=0:
                value = 1<<int(roles[i])
                row['hit'] = int(bool(p['new'] & value))
                row['repeat'] = int(bool(p['old'] & value))
            if i in pairs:
                j = pairs[i]
                row['pair'] = j//2+1
                add('exchange',j)
                add('background',j)
            if p['turn']==0 and p['dialogue'] in at_end:
                row['ending'] = 1
                add('final',at_end[p['dialogue']])
        data.append(row)
    return data


def measure(rows,social):
    x = {k:np.array([r[k] for r in rows]) for k in HEAD}
    def signal(view):
        return np.column_stack([x[view+'_'+arm].astype(np.int32).view(np.float32) for arm in VIEWS])
    def kept(view):
        act = x[view+'_ask'].astype(bool)
        return np.column_stack((act,act[:,None] & (signal(view)>=0)))
    names = x['dialogue']
    all_ = np.ones(len(rows),bool)
    live = kept('native')
    differences = ((2,1),(2,0),(1,0))
    if social:
        return stats(names,dict(exposure=(all_,live[:,:,None])),ARMS,differences)
    active = x['primary']==1
    call = x['call']==1
    pending = ~call
    paired = x['pair']>0
    hit = (x['hit']==1)[:,None] & live
    repeat = (x['repeat']==1)[:,None] & live
    wrong = (x['wrong']==1)[:,None] & live
    blocked = live & (x['same_service']==0)[:,None]
    unrelated = live & (x['contrast']==0)[:,None]
    assert not (blocked & hit).any() and not (hit & ~unrelated).any()
    assert not hit[~active].any()
    metrics = dict(questions=(all_,live),hits=(active,hit),lost=(active,hit[:,0,None]&~hit),
                   later_hits=(active & (x['turn']>0),hit),opening_hits=(active & (x['turn']==0),hit),
                   blocked=(all_,blocked),blocked_correct=(active,hit & blocked),
                   unrelated_correct=(active,hit & unrelated),at_call=(call,live),
                   wrong=(pending,wrong),repeated=(pending,repeat),terminal=(x['ending']==1,kept('final')),
                   paired_live=(paired,live),paired_native_hit=(paired,hit),
                   replacement=(paired,kept('background')),exchanged=(paired,kept('exchange')),
                   paired_hit_without_interruption=(paired,hit & ~kept('background')))
    report = stats(names,{k:(s,v[:,:,None]) for k,(s,v) in metrics.items()},ARMS,differences)
    order = np.flatnonzero(paired)
    ix = order[np.argsort(x['pair'][order])].reshape(-1,2)
    assert len(set(names[order]))==len(order)
    assert np.array_equal(x['pair'][ix[:,0]],x['pair'][ix[:,1]])
    assert np.array_equal(x['turn'][ix[:,0]],x['turn'][ix[:,1]])
    change = signal('native')[ix]-signal('exchange')[ix[:,::-1]]
    # Compare at 1e-5 logit resolution to avoid counting a batch arithmetic tie.
    assert np.max(np.abs(change[:,:,0]))<=1.e-5
    win = change>1.e-5
    tie = np.abs(change)<=1.e-5
    accuracy = (win+.5*tie).mean(1)
    paired_stats = dict(native_preferred=accuracy,both=win.all(1),ties=tie.mean(1))
    report.update(stats(np.arange(len(ix)),{k:(np.ones(len(ix),bool),v[:,:,None])
                            for k,v in paired_stats.items()},VIEWS,((1,0),)))
    return report


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    check = cli.parse_args().verify
    path = HERE/'results.json'
    fit = load(HERE/'fit.json')
    assert fit['protocol']==PLAN
    if not check:
        other = load(HERE/'interruptions.json')
        panels = {s:frozen(s,fit,other) for s in HELD}
    report = dict(protocol=PLAN,arms=list(ARMS),results={})
    for s in HELD:
        domain = 'active-goal-'+s
        if check:
            digest = load(path)['results'][s]['manifest']
            rows = rows_from(domain,digest,HEAD)
        else:
            rows = ledger(s,panels[s])
            digest = publish('toolVSS/'+domain+'-v1',HEAD,[tuple(r[k] for k in HEAD) for r in rows])
            assert rows_from(domain,digest,HEAD)==rows
        result = measure(rows,s=='soda')
        result['manifest'] = digest
        report['results'][s] = result
        print(s,result.get('native_preferred'),result.get('hits',result.get('exposure')),flush=True)
    if check:
        assert report==load(path)
    else:
        path.write_text(json.dumps(report,indent=2)+'\n')
