"""Aggregate steps by dialogue and keep paired uncertainty at the dialogue level."""
import argparse
import json
import numpy as np

from ledger import HEADER, PREFIX, SCALE, ledger, rows_from, publish
from menus import HERE, q, pack
from fit import SEEDS, ARMS, DESIGN
from freeze_actions import NAMES

RISK = HERE.parent/'request_on_path'/'risk-results.json'
MODES = ('previous',*ARMS)
GROUPS = ([0],)+tuple([NAMES.index(f'{arm}_{s}') for s in SEEDS] for arm in ARMS)


def contrast(delta):
    n = len(delta)
    effects,counts = np.unique(np.rint(delta*len(SEEDS)).astype(int),return_counts=True)
    resamples = np.random.default_rng(731).multinomial(n,counts/n,size=10000) @ effects
    draws = resamples/len(SEEDS)
    return [round(x,4) for x in (float(delta.sum()),*np.percentile(draws,[2.5,97.5]).tolist())]


def report(split,records,*,names=NAMES,groups=GROUPS,modes=MODES,online=False,unrestricted=False,pairs=None):
    rows = list(records)
    uid = np.array([r[0] for r in rows])
    starts = np.r_[0,1+np.flatnonzero(uid[1:]!=uid[:-1])]
    assert len(starts)==len(np.unique(uid))
    group = np.cumsum(np.isin(np.arange(len(rows)),starts))-1
    rest = np.array([r[1:] for r in rows],np.int64)
    step,due,tx,goal,new,availability = rest[:,:len(PREFIX)-1].T
    assert (step==2*(np.arange(len(step))-starts[group])).all()
    assert ((availability>0)==due).all()
    arrays = np.moveaxis(rest[:,len(PREFIX)-1:].reshape(len(rows),len(names),-1),2,0)
    if online:
        hidden,visible,move,silent = arrays
    else:
        hidden,visible,move,silent,forecast,decision = arrays
    def total(x):
        return np.add.reduceat(x,starts,axis=0)
    def every(x):
        return np.logical_and.reduceat(x,starts,axis=0)
    multi = total(due)>1
    reads = total(tx)==0
    local = total(goal>=2)>0
    old = q.load(RISK)[split]
    result = dict(turns=len(rows),dialogues=len(starts),multi=int(multi.sum()),reads=int(reads.sum()),
                  inputs=list(names))
    if not online:
        result["logloss"] = dict(
                      forecast=(forecast.mean(0)/SCALE).round(6).tolist(),
                      decision=(decision.mean(0)/SCALE).round(6).tolist())
    for policy,col in [('all',1),('read',3)]:
        if policy=='all' and online and not unrestricted:
            continue
        if policy=='all':
            h,v,d = hidden%5,visible%5,move
        else:
            h,v,d = np.where(hidden>=5,hidden-5,0),np.where(visible>=5,visible-5,0),np.where(visible>=5,move,silent)
            assert (h<3).all() and (v<3).all()
        valid = (h==2)|(h==4)
        bad = ~np.where(due[:,None],valid,h==0)
        cumulative = bad.cumsum(0)
        before = cumulative-bad
        live = before==before[starts][group]
        first = live & bad
        complete = every(~bad)
        wrong = total(first&((h==1)|(h==3)))
        wrong_tx = total(first&(h==3))
        missed = total(first&(h==0))
        assert (complete+wrong+missed==1).all()
        visible_exact = (v==2)|(v==4)
        visible_bad = (v==1)|(v==3)
        changes = dict(proposals=total(v>0),wrong_all=total(visible_bad),wrong_transaction=total(v==3))
        if split!='soda':
            changes.update(hidden=complete,hidden_multiple=complete&multi[:,None],hidden_wrong=wrong,
                           hidden_tx=wrong_tx,hidden_calls=total(live&valid),
                           complete=every(np.where(due[:,None],visible_exact,v==0)),
                           local_exact=total((goal>=2)[:,None]&visible_exact),
                           local_wrong=total((goal>=0)[:,None]&visible_bad&(d>=2)),
                           sequence=local[:,None]&every(np.where((goal>=2)[:,None],visible_exact,d==goal[:,None])),
                           hidden_unseen=complete&(total(new)>0)[:,None])
        for k,array in changes.items():
            if k in old:
                assert array[:,0].sum()==old[k]['totals'][col],(split,k,array[:,0].sum(),old[k],col)
        if online and not unrestricted:
            changes.update(prefix_volume=total(h>0),prefix_exact=total(h==2))
        if split!='soda':
            changes.update(wrong_reads=wrong-wrong_tx,omitted=missed,
                           read_only_success=complete&reads[:,None],
                           paths_requiring_tx=complete&~reads[:,None],
                           read_failures_on_transaction_paths=total(first & ~reads[group,None] & ((h==1)|((h==0)&(tx[:,None]==0)))))
            changes['balance']=complete.astype(int)-changes['wrong_reads']
        if split!='soda' and online and unrestricted:
            premature = first & (h==3) & ~due[:,None]
            old_tx = premature[:,:1]
            changes.update(retained=complete&complete[:,:1],gained=complete&~complete[:,:1],
                           lost=~complete&complete[:,:1],premature_tx=total(premature),
                           old_tx_not_reached=total(old_tx&~live),
                           old_tx_repeated=total(old_tx&premature),
                           old_tx_silent=total(old_tx&live&(h==0)),
                           old_tx_read=total(old_tx&live&(h==1)),
                           new_premature_tx=total(~old_tx&premature))
            assert (total(old_tx)==total(old_tx&~live)+total(old_tx&premature)
                    +total(old_tx&live&((h==0)|(h==1)))).all()
        raw = {k:x.sum(0).tolist() for k,x in changes.items()}
        mean = {k:[round(float(np.mean(np.asarray(v)[g])),4) for g in groups] for k,v in raw.items()}
        comparison = {}
        if split!='soda':
            comparisons = [(1,0),(2,0),(2,1)] + ([] if online else [(3,0),(3,2)])
            for j,i in (comparisons if pairs is None else pairs):
                delta = {}
                for k in ('hidden','hidden_multiple','hidden_wrong','hidden_tx','hidden_calls','balance','complete'):
                    a = changes[k]
                    delta[k] = contrast(a[:,groups[j]].mean(1)-a[:,groups[i]].mean(1))
                comparison[modes[j]+'_vs_'+modes[i]]=delta
        result[policy] = dict(raw=raw,mean=mean,change=comparison)
    return result


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    path = HERE/'results.json'
    info = dict(protocol=DESIGN,order=MODES,seeds=SEEDS,frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in pack.SPLITS:
        name = 'earned-operations-'+split
        if args.verify:
            digest = q.load(path)[split]['manifest']
        else:
            rows = list(ledger(split))
            report(split,rows)
            digest = publish('toolVSS/'+name+'-v1',HEADER,rows)
        values = rows_from(name,digest,HEADER)
        info[split] = dict(report(split,(tuple(a[k] for k in HEADER) for a in values)),manifest=digest)
        for mode in ('all','read'):
            print(split,mode,info[split][mode]['mean'],flush=True)
    if args.verify:
        assert json.loads(json.dumps(info))==q.load(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
