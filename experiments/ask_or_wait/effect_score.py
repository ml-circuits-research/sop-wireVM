"""Pair the frozen choices with the earlier experiment's two executed continuations."""
import argparse
import json
import numpy as np

from fit_effects import q,HERE,PLAN,DATA,NAMES,LABELS
from simulation import HEAD as PRIOR
from frame_score import rows_from
from score import stats
from experiments.e37_planning.export import publish
from wirevm.tools.ask_or_wait import Effects


ARMS = ('silence','always','public')+NAMES
HEAD = ('dialogue','turn','group','public')+tuple(a+'_'+k for a in NAMES for k in ('ask',)+LABELS)
PAIRS = ((1,0),(2,0),(3,0),(4,0),(4,3),(4,2))


def prior(split):
    report = q.load(q.HERE/'results.json')[split]
    return report,rows_from('one-clarification-'+split,report['manifest'],PRIOR)


def records(split,base):
    blob = (DATA/(split+'.json')).read_bytes()
    frozen = q.load(HERE/'frozen.json')
    assert frozen['protocol']==PLAN and q.sha(blob)==frozen[split]['sha256']
    assert frozen['fit']==q.sha((HERE/'fit.json').read_bytes())
    choices = {uid:line for uid,*line in json.loads(blob)}
    for r in base:
        if r['choice_offered']:
            n = r['dialogue']
            t,g,public,scores = choices[n]
            assert t==r['choice_turn'] and public==r['choice_public']
            row = [n,t,g,public]
            for x in scores:
                row.append(int(Effects(*x).ask))
                row.extend(np.asarray(x,np.float64).view(np.int64).tolist())
            yield dict(zip(HEAD,row,strict=True))


def effects(row,arm):
    x = np.array([row[arm+'_'+k] for k in LABELS],np.int64).view(np.float64)
    value = Effects(*map(float,x))
    assert np.all((x>=0)&(x<=1)) and value.ask==row[arm+'_ask']
    return value


def within(groups,take,p,targets):
    hit = targets['productive'][:,1].astype(bool)
    expected = {k:float(z[:,0].sum()) for k,z in targets.items()}
    swaps = cross = wins = ties = pairs = mixed = 0
    for g in np.unique(groups[groups>=0]):
        mask = groups==g
        share = take[mask].mean()
        if 0<share<1:
            swaps += int(take[mask].sum())
            cross += 1
        for k,z in targets.items():
            expected[k] += share*(z[mask,1]-z[mask,0]).sum()
        gap = p[mask & hit,None]-p[mask & ~hit]
        mixed += int(gap.size>0)
        pairs += gap.size
        wins += int((gap>0).sum())
        ties += int((gap==0).sum())
    return dict(groups=len(set(groups)-{-1}),movable=swaps,partly_selected=cross,
                random={k:round(float(v),3) for k,v in expected.items()},
                mixed=mixed,pairs=pairs,wins=wins,ties=ties,
                auc=round((wins+.5*ties)/pairs,5) if pairs else None)


def score(split,old,base,ledger):
    lookup = {r['dialogue']:r for r in ledger}
    assert len(lookup)==len(ledger)==sum(r['choice_offered'] for r in base)
    a = np.zeros((len(base),len(ARMS)),bool)
    p = np.zeros_like(a,float)
    groups = np.full(len(base),-1)
    for i,r in enumerate(base):
        if r['choice_offered']:
            row = lookup[r['dialogue']]
            assert row['turn']==r['choice_turn'] and row['public']==r['choice_public']
            groups[i] = row['group']
            a[i,1:3] = True,row['public']
            for j,name in enumerate(NAMES,3):
                v = effects(row,name)
                a[i,j],p[i,j] = v.ask,v.productive

    def col(k):
        x = np.array([[r[arm+'_'+k] for arm in ('silence','choice')] for r in base])
        return np.where(a,x[:,1:2],x[:,:1])

    result = dict(source=old['manifest'],offered=a.sum(0).tolist())
    assert np.array_equal(col('offered'),a)
    if split=='soda':
        result.update(wrong=col('wrong').sum(0).tolist())
        return result
    users = np.array([r['dialogue'] for r in base])
    all_ = np.ones(len(base),bool)
    strict = col('strict')
    assert np.all(col('wrong')>=col('wrong')[:,:1])
    metrics = {k:(all_,col(k)) for k in ('strict','complete','wrong','wrong_transaction')}
    metrics['multiple'] = np.array([r['calls']>1 for r in base]),strict
    metrics['unseen'] = np.array([bool(r['unseen']) for r in base]),strict
    result.update(stats(users,{k:(m,z[:,:,None]) for k,(m,z) in metrics.items()},ARMS,PAIRS))
    for k,(m,z) in metrics.items():
        result[k]['totals'] = z[m].sum(0).tolist()
        result[k]['gained'] = (z[m]>z[m,:1]).sum(0).tolist()
        result[k]['lost'] = (z[m]<z[m,:1]).sum(0).tolist()
        assert result[k]['totals'][:2]==old[k]['totals'][:2]
    result['counts'] = {k:col(k).sum(0).tolist() for k in ('productive','matched','answered','premature')}
    result['counts'].update(declined=(a-col('answered')).sum(0).tolist(),
                            immediate_wrong=(col('answered')-col('productive')).sum(0).tolist())
    domain = np.array([r['choice_domain'] for r in base])
    result['revert'] = {arm:{name:int(np.where(domain==i,strict[:,0],strict[:,j]).sum())
                        for i,name in enumerate(old['domains']) if np.any(a[:,j] & (domain==i))}
                        for j,arm in enumerate(ARMS) if j}
    result['within'] = {arm:within(groups,a[:,j],p[:,j],{k:col(k) for k in
                         ('productive','strict','wrong','wrong_transaction')}) for j,arm in enumerate(NAMES,3)}
    return result


def survives(report,j):
    for split in ('dev','test'):
        for metric in ('strict','wrong','wrong_transaction'):
            t = report[split][metric]['totals']
            if (t[j]>t[0])!=(metric=='strict'):
                return False
    return True


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--publish',action='store_true')
    mode.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    path = HERE/'results.json'
    report = dict(protocol=PLAN,arms=list(ARMS),frozen=q.sha((HERE/'frozen.json').read_bytes()))
    for split in q.SPLITS:
        old,base = prior(split)
        tag = 'ask-or-wait-'+split
        if args.verify:
            digest = q.load(path)[split]['manifest']
            rows = rows_from(tag,digest,HEAD)
        else:
            rows = list(records(split,base))
        result = score(split,old,base,rows)
        if args.publish:
            digest = publish('toolVSS/'+tag+'-v1',HEAD,[tuple(r[k] for k in HEAD) for r in rows])
            assert rows_from(tag,digest,HEAD)==rows
        if args.publish or args.verify:
            result['manifest'] = digest
        print(split,{k:v.get('totals',v) if isinstance(v,dict) else v for k,v in result.items() if k!='revert'})
        report[split] = result
    report['eligible'] = [arm for j,arm in enumerate(ARMS) if j and survives(report,j)]
    print('eligible',report['eligible'])
    if args.verify:
        assert q.load(path)==report
    elif args.publish:
        path.write_text(json.dumps(report,indent=2)+'\n')
