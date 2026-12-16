"""Join frozen choices to the operation log. Recompute primary and control results from indices."""
import argparse
from collections import Counter
import csv
import json
import numpy as np

import freeze_names as f
from freeze_names import ARMS,HERE,PLAN,OUT,SPLITS,PARENT,q,sha
from transition_scores import HEAD,stats,rows_from,publish

ATTR = ('direct','new_role','new_service','both_new','lost','wrong','both_new_wrong')
DELTA = ('dialogue','turn','early_index','early_move','early_tx','expressions',
         'late_changed','early_changed','late_exact','early_exact')+tuple(
         arm+'_'+k for arm in ARMS[1:] for k in ATTR)


def attribution(words,c,old,proposed,obs,links):
    a = Counter()
    if not proposed:
        return [0]*len(ATTR)
    gold = obs[1] if obs and obs[0]==c else {}
    earlier = old[1] if old and old[0]==c else {}
    for k,v in proposed.items():
        if earlier.get(k)==v:
            continue
        sources = [links[tuple(p)] for p,meaning in words if meaning==v]
        if not sources:
            continue
        new_k = all(k not in r for r,s in sources)
        new_s = all(c[0] not in s for r,s in sources)
        if gold.get(k)==v:
            a.update(direct=1,new_role=int(new_k),new_service=int(new_s),both_new=int(new_k and new_s))
        else:
            a.update(wrong=1,both_new_wrong=int(new_k and new_s))
            a['lost'] += int(k in earlier and earlier[k]==gold.get(k))
    return [a[x] for x in ATTR]


def generate(split):
    f.names()
    with (OUT/'names.csv').open() as stream:
        links = {tuple(r['expression'].split()):(r['role_names'].split(),r['services'].split())
                 for r in csv.DictReader(stream)}
    ds = {} if split=='soda' else dict(q.source(split)[1])
    for ordinal,(uid,steps,ids,diff) in enumerate(f.changes(split)):
        for t,(_,idx,serial,late,early,edits) in diff.items():
            move,_,menu = steps[t//2]
            obs = None if split=='soda' else ds[uid][t+1][1]
            previous = ids[t//2][1]
            def action(i,args):
                if i<2:
                    assert args is None
                    return None
                return tuple(menu[i-2][0]),args
            old = action(previous,menu[previous-2][1] if previous>=2 else None)
            choices = action(previous,late),action(idx,early)
            local = menu[idx-2][-1] if idx>=2 else None
            direction = (local if local is not None else 1) if idx>=2 else (move if not serial else 0)
            tx = int(idx>=2 and menu[idx-2][3])
            name = str(ordinal) if split=='soda' else uid
            exact = [int(bool(a) and bool(obs) and a==obs[:2]) for a in choices]
            labels = [attribution(edits,a[0] if a else None,old,a[1] if a else None,obs,links) for a in choices]
            yield (name,t,idx,direction,tx,len(edits),*(int(a!=old) for a in choices),
                   *exact,*labels[0],*labels[1])


def summary(split,rows):
    old = q.load(PARENT/'results.json')[split]
    prior = rows_from('joint-transition-'+split,old['manifest'],HEAD)
    diff = {(r['dialogue'],r['turn']):r for r in rows}
    assert len(diff)==len(rows)==q.load(HERE/'frozen.json')[split]['prefixes']
    assert sum(r['expressions']<1 for r in rows)==0
    def column(k):
        return np.array([r[k] for r in prior])
    y = column('target')
    call = y!=0
    names = column('dialogue')
    uid,ix = np.unique(names,return_inverse=True)
    def copy(k):
        return np.repeat(column('scores_'+k)[:,None],3,axis=1)
    index,move,tx = copy('index'),copy('move'),copy('transaction')
    exact = (index>=2) & (index==y[:,None])
    changed = np.zeros_like(exact)
    for j,item in enumerate(prior):
        r = diff.pop((item['dialogue'],item['turn']),None)
        if r:
            index[j,2] = r['early_index']
            move[j,2] = -1 if item['opening'] else r['early_move']
            tx[j,2] = r['early_tx']
            exact[j,1:] = r['late_exact'],r['early_exact']
            changed[j,1:] = r['late_changed'],r['early_changed']
    active = index>=2
    assert not diff and np.all(~exact | (active & call[:,None]))
    assert np.all(changed | (exact==exact[:,:1])) and np.all(changed | (active==active[:,:1]))
    wrong = active & ~exact
    danger = wrong & tx.astype(bool)
    out = dict(dialogues=len(uid),decisions=len(names),changed=changed.sum(0).tolist(),
               transfer={a:{k:sum(r[a+'_'+k] for r in rows) for k in ATTR} for a in ARMS[1:]})
    if split=='soda':
        assert not call.any() and old['proposals'][1]==int(active[:,0].sum())
        return dict(out,proposals=active.sum(0).tolist(),transactional=danger.sum(0).tolist())
    def every(matrix):
        a = np.ones((len(uid),3),bool)
        np.logical_and.at(a,ix,matrix)
        return a
    def any_turn(mask):
        return np.bincount(ix,weights=mask)>0
    matched = exact | (~call[:,None] & ~active)
    alive = np.ones((len(uid),3),bool)
    reached = np.empty_like(matched)
    for i,n in enumerate(ix):
        reached[i] = alive[n]
        alive[n] &= matched[i]
    assert np.array_equal(alive,every(matched))
    goal = column('goal')
    local = goal>=2
    all_paths = np.ones(len(uid),bool)
    all_steps = np.ones(len(ix),bool)
    paths = dict(complete=(all_paths,alive),entry=(all_paths,every(matched | (column('opening')==0)[:,None])),
                 multiple=(np.bincount(ix,weights=call)>1,alive),unseen=(any_turn(column('new')),alive),
                 sequence=(any_turn(local),every(np.where(local[:,None],exact,move==goal[:,None]))),
                 first_wrong=(all_paths,~every(~(reached & wrong))),
                 first_transaction=(all_paths,~every(~(reached & danger))))
    turns = dict(calls=(call,exact),wrong_all=(all_steps,wrong),wrong_transaction=(all_steps,danger),
                 replayed=(call,reached & exact),first_call=(column('first')==1,exact),switch=(goal==1,exact),
                 local_exact=(local,exact),local_wrong=(goal>=0,wrong & (move>=2)))
    for groups,metrics in [(uid,paths),(names,turns)]:
        out.update(stats(groups,{k:(use,z[:,:,None]) for k,(use,z) in metrics.items()},ARMS,((1,0),(2,0),(2,1))))
        for k,(use,z) in metrics.items():
            value = out[k]
            value.update(totals=z[use].sum(0).tolist(),gained=(z[use]&~z[use,:1]).sum(0).tolist(),
                         lost=(~z[use]&z[use,:1]).sum(0).tolist())
            assert value['totals'][0]==old[k]['totals'][1] and old[k]['n']==value['n'],k
    out['domains'] = {d:alive[any_turn(column('domain')==i)].sum(0).tolist() for i,d in enumerate(old['domains'])}
    return out


def decision(report):
    def qualify(j):
        if report['soda']['proposals'][j]>report['soda']['proposals'][0]:
            return False
        if report['test']['complete'][ARMS[j]+'-original'][1]<=0:
            return False
        for s in ('dev','test'):
            def diff(k):
                a = report[s][k]['totals']
                return a[j]-a[0]
            if diff('complete')<=0 or diff('wrong_all')>0 or diff('wrong_transaction')>0:
                return False
        return True
    keep = [ARMS[j] for j in (1,2) if qualify(j)]
    early = (report['test']['complete']['early-late'][1]>0 and report['dev']['complete']['early-late'][0]>0)
    return dict(eligible=keep,early_advantage=early,
                retain=('early' if early and 'early' in keep else keep[0] if keep else 'original'))


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    opts = cli.add_mutually_exclusive_group()
    opts.add_argument('--publish',action='store_true')
    opts.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    path = HERE/'results.json'
    report = dict(protocol=PLAN,arms=list(ARMS),frozen=sha((HERE/'frozen.json').read_bytes()))
    for split in SPLITS:
        key = 'shared-names-'+split
        if args.verify:
            digest = q.load(path)[split]['manifest']
            rows = rows_from(key,digest,DELTA)
        else:
            raw = list(generate(split))
            rows = [dict(zip(DELTA,r,strict=True)) for r in raw]
        result = summary(split,rows)
        if args.publish:
            digest = publish('toolVSS/'+key+'-v1',DELTA,raw)
            assert rows_from(key,digest,DELTA)==rows
        if args.publish or args.verify:
            result['manifest'] = digest
        if args.publish or args.verify:
            replay = q.load(HERE/'replay.json')[split]
            for k in ('complete','first_wrong','first_transaction','replayed') if split!='soda' else ('proposals','transactional'):
                assert (result[k]['totals'] if split!='soda' else result[k])==replay[k]
        report[split] = result
        print(split,result['changed'],result.get('complete',result.get('proposals')),result['transfer'],flush=True)
    report.update(decision(report))
    print(report['retain'])
    if args.verify:
        assert q.load(path)==report
    else:
        (path if args.publish else OUT/'preliminary.json').write_text(json.dumps(report,indent=2)+'\n')
