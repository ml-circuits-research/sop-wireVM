"""Paired scoring after both held sets are frozen. All ledgers contain numbers and IDs only."""
import argparse
import json
import numpy as np

from build import OUT as PAIRS, HERE as PANEL, source, change, SPLITS
from prepare_hidden import HERE, OUT, PLAN, ORIGINAL, load, sha
from frame_score import rows_from
from evaluate import HEAD as OLD
from measure import KINDS
from score import stats
from experiments.e37_planning.export import publish

ARMS = ('speech_prior','speech_mixed','full_prior','full_mixed')
DELTA = ((1,0),(3,2))
HEAD = OLD[:6]+tuple(a+'_'+k for a in ARMS for k in ('offered','exact'))
TWIN = ('dialogue','turn','kind')+tuple(a+'_'+k for a in ARMS for k in ('both','wrong','names'))


def operations(split,ds,answers):
    prior = load(ORIGINAL/'results.json')['results'][split]
    previous = rows_from('revisable-state-'+split,prior['manifest'],OLD)
    frozen = {tuple(k):p for k,p in answers}
    result = []
    for earlier in previous:
        n,i = key = earlier['dialogue'],earlier['turn']
        row = dict.fromkeys(HEAD,0)
        row.update({k:earlier[k] for k in HEAD[:6]})
        if key in frozen:
            proposals = frozen.pop(key)
            call = ds[n][i+1][1]
            for model,p in proposals.items():
                assert earlier['move']==p['move']>=2
                correct = bool(call and call[0]==tuple(p['method']) and p['values']==call[1])
                row[model+'_offered'] = int(p['complete'])
                row[model+'_exact'] = int(p['complete'] and correct)
        else:
            assert row['move']<2
        assert earlier['free_exact']==row['full_prior_exact'] and earlier['free_full']==row['full_prior_offered']
        result.append(row)
    assert not frozen
    return result


def pairs(split,ds,answers):
    path = PAIRS/(split+'-panel.json')
    assert sha(path.read_bytes())==load(PANEL/'frozen.json')['splits'][split]['panel']
    result = []
    for item,(a,b) in zip(load(path),answers,strict=True):
        n,i = item['left']
        first = ds[n][i+1][1]
        row = dict(dialogue=n,turn=i,kind=KINDS.index(item['kind']))
        named = set()
        if item['kind']=='natural':
            m,j = item['right']
            second = ds[m][j+1][1]
        elif first:
            second = (first[0],change(first[1],item['old'],item['new']))
            named = {k for k,v in first[1].items() if v==item['old']}
        else:
            second = None
        for model in ARMS:
            good,wrong,names = True,False,bool(named)
            for p,target in ((a[model],first),(b[model],second)):
                same = bool(target and tuple(p['method'] or ())==target[0])
                exact = same and p['complete'] and p['values']==target[1]
                good &= exact if target else p['move']==0
                wrong |= p['complete'] and not exact
                names &= same and all(p['values'].get(k)==target[1][k] for k in named)
            row[model+'_both'] = int(good)
            row[model+'_wrong'] = int(wrong)
            row[model+'_names'] = int(names)
        result.append(row)
    return result


def values(data,k):
    return np.array([[r[m+'_'+k] for m in ARMS] for r in data],bool)


def report(names,metrics):
    return stats(names,{k:(mask,a[:,:,None]) for k,(mask,a) in metrics.items()},ARMS,DELTA)


def outcomes(data):
    x = {k:np.array([r[k] for r in data]) for k in HEAD[:6]}
    names,goal = x['dialogue'],x['goal']
    local,all_,unseen = goal>=2,goal>=0,x['unseen'].astype(bool)
    exact,full = values(data,'exact'),values(data,'offered')
    assert np.all(~exact | full)
    wrong = full & ~exact
    net = exact.astype(int)-wrong
    out = report(names,dict(exact=(local,exact),wrong=(all_,wrong),net=(all_,net),
        transactional=(all_,wrong & x['transaction'][:,None].astype(bool)),
        false_activation=(goal==0,wrong),departure=(goal==1,wrong),
        unseen_exact=(local & unseen,exact),unseen_wrong=(unseen,wrong),unseen_net=(unseen,net)))
    groups,idx = np.unique(names,return_inverse=True)
    use = np.bincount(idx,weights=local)>0
    seq = np.ones((len(groups),len(ARMS)),bool)
    np.logical_and.at(seq,idx,np.where(local[:,None],exact,(x['move']==goal)[:,None]))
    out.update(report(groups,dict(sequence=(use,seq))))
    for k,v in [('exact',exact),('wrong',wrong),('sequence',seq[use])]:
        out[k]['changes'] = {ARMS[j]:dict(gained=int((v[:,j]&~v[:,i]).sum()),
                                          lost=int((~v[:,j]&v[:,i]).sum())) for j,i in DELTA}
    return out


def paired(data):
    out = {}
    for i,kind in enumerate(KINDS):
        rows = [r for r in data if r['kind']==i]
        keys = ['both','wrong']+(['names'] if kind=='dependent' else [])
        names = [r['dialogue'] for r in rows]
        assert len(names)==len(set(names))
        out[kind] = report(names,{k:(np.ones(len(rows),bool),values(rows,k)) for k in keys})
    return out


def verify_prior(split,records):
    baseline = load(ORIGINAL/'results.json')['results'][split]
    for k in ('exact','wrong','sequence','unseen_exact','unseen_wrong','net'):
        assert records['operations'][k]['totals'][2]==baseline[k]['totals'][2]
    pairs = load(PANEL/'results.json')['splits'][split]['results']
    for kind,group in pairs.items():
        metrics = [('both','both'),('wrong','either_wrong')]
        if kind=='dependent':
            metrics.append(('names','names_correct'))
        for current,prior in metrics:
            assert records['pairs'][kind][current]['totals'][::2]==group[prior]['totals'][1:]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    check = parser.parse_args().verify
    lock = load(HERE/'frozen.json')
    assert lock['protocol']==PLAN and lock['weights']==load(HERE/'fit.json')['sha256']
    path = HERE/'results.json'
    info = dict(protocol=PLAN,order=list(ARMS),splits={})
    if not check:
        for split in SPLITS[1:]:
            assert sha((OUT/(split+'.json')).read_bytes())==lock['splits'][split]['sha256']
    for split in SPLITS[1:]:
        if not check:
            ds = dict(source(split)[1])
            answers = load(OUT/(split+'.json'))
        records = {}
        for label,head,form,summarize in [('operations',HEAD,operations,outcomes),('pairs',TWIN,pairs,paired)]:
            tag = 'incomplete-memory-'+label+'-'+split
            if check:
                digest = load(path)['splits'][split][label]['manifest']
                data = rows_from(tag,digest,head)
            else:
                data = form(split,ds,answers[label])
                digest = publish('toolVSS/'+tag+'-v1',head,[tuple(v[k] for k in head) for v in data])
                assert rows_from(tag,digest,head)==data
            record = summarize(data)
            record['manifest'] = digest
            records[label] = record
        verify_prior(split,records)
        info['splits'][split] = records
        print(split,records['pairs']['dependent'],records['operations']['exact'],flush=True)
    if check:
        assert info==load(path)
    else:
        path.write_text(json.dumps(info,indent=2)+'\n')
