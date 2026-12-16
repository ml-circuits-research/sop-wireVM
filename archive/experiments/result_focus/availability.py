"""Check whether an exact choice exists where a frozen policy actually needs one."""
from collections import Counter
from multiprocessing import get_context
import argparse
import json
import torch
from identify import HERE, TEST_FIELDS, rows_from, q
from score_focus import HEADER, HEAD, PARENT
from hidden import selector, publish
from visibility import FIELDS, choices
from wirevm.tools.joint_transition import transitions
from wirevm.tools.result_focus import frame, hypothesis

LABELS = ('exact','same_role','witnessed','state','any_row','public','with_system','method','absent')
OUTPUT = ('dialogue','turn','phase','observed','base','focus','oracle','oracle_match')
# Phase is 0 at a first-call error, 1 if a reached link has an incorrect or tied row, 2 if correct.
# Observed is 0 for no call, 1 for a mismatched one and 2 for an exact call.


def ledgers(split):
    def read(tag, src, header):
        return rows_from(tag+'-'+split, q.load(src)[split]['manifest'], header)
    previous = read('joint-transition', PARENT/'results.json', HEAD)
    replay = read('result-focus', HERE/'results.json', HEADER)
    bounds = read('observable-arguments', HERE.parent/'combined_evidence'/'visibility.json', FIELDS)
    links = rows_from('result-links-'+split, q.load(HERE/(split+'-links.json'))['manifest'], TEST_FIELDS)
    old = {(r['dialogue'],r['turn']):r for r in bounds}
    linked = {(r['dialogue'],r['next_turn']-1):r for r in links}
    stopped = set()
    for e,r in zip(previous,replay,strict=True):
        key = uid,t = e['dialogue'],e['turn']
        assert key == (r['dialogue'],r['turn'])
        if uid in stopped:
            continue
        proposal = r['hidden_semantic']
        assert 0 <= proposal <= 4
        result = 0 if not proposal else 1 if proposal in (1,3) else 2
        if e['target']:
            if old[key]['first_call'] and result != 2:
                yield uid,t,result,old[key],None
            elif key in linked:
                yield uid,t,result,old[key],linked[key]
        expected = 2 if e['target'] else 0
        if result != expected:
            stopped.add(uid)


def measure(item):
    uid,t,result,row,link = item
    history,spoken = [],[]
    for i,(text,obs) in enumerate(q.ds[uid][:t+1]):
        actual = (text,q.syntax[text],obs)
        spoken.append(actual)
        history.append(('',None,obs) if i%2 else actual)
    goal = q.ds[uid][t+1][1][:2]
    def assess(view):
        options = transitions(q.policy,view)
        choice = options.action(scorer.pick(options))
        code = 0 if not choice else 1+int(choice==goal)
        if not link:
            exact = any(d.complete and (d.projection.contract.name,d.values)==goal for d in options.decisions)
            assert not exact or row['exact']
            # 0 exact in original, 1 available only with alternate, then LABELS[1:] shifted by 1.
            level = next((i for i,k in enumerate(LABELS[:-1],1) if row[k]),len(LABELS))
            return 0 if exact else level,code
        checks = choices((options,options),(view,view),spoken,*goal)[:8]
        assert list(checks)==sorted(checks)
        return next((i for i,c in enumerate(checks) if c),8),code
    base = assess(history)
    if not link:
        assert base[1]==result and not any(h[2] for h in history)
        return uid,t,0,result,base[0],-1,-1,-1
    j,rows,_ = frame(history)
    assert j == link['result_turn'] and len(rows)==link['count']
    target,chosen = link['target'],link['user_semantic']
    ideal = assess(hypothesis(history,j,rows[target]))
    focus = base if chosen<0 else ideal if chosen==target else assess(hypothesis(history,j,rows[chosen]))
    assert focus[1] == result
    return uid,t,1+int(chosen==target),result,base[0],focus[0],ideal[0],int(ideal[1]==2)


def summarize(split,rows):
    pre = [r for r in rows if not r['phase']]
    links = [r for r in rows if r['phase']]
    good = [r for r in links if r['phase']==2]
    expected = q.load(HERE/'exposure.json')[split]['semantic']
    for i,k in enumerate(('before_omitted','before_wrong')):
        assert sum(r['observed']==i for r in pre)==expected['stops'][k]
    assert len(links)==expected['reached_next_call']
    assert len(good)==expected['rank_free_correct_at_next']
    assert all(a[:3]==(r['dialogue'],r['turn'],r['observed'])
               and r['phase']==(0 if a[4] is None else 1+int(a[4]['target']==a[4]['user_semantic']))
               for a,r in zip(ledgers(split),rows,strict=True))
    assert all(r['focus']==r['oracle'] and r['oracle_match']==(r['observed']==2) for r in good)
    assert all(r['focus']==0 for r in links if r['observed']==2)
    assert all(r['oracle']==0 for r in links if r['oracle_match'])
    first_labels = ('exact','alternate',*LABELS[1:])
    def stage(group):
        return dict(n=len(group),matched=sum(r['observed']==2 for r in group),
                    ideal_matched=sum(r['oracle_match'] for r in group),
                    gained_matches=sum(r['oracle_match'] and r['observed']!=2 for r in group),
                    lost_matches=sum(not r['oracle_match'] and r['observed']==2 for r in group),
                    exact_offered_but_waited=sum(r['focus']==0 and r['observed']==0 for r in group),
                    added_by_ideal=sum(r['base']!=0 and r['oracle']==0 for r in group),
                    lost_by_ideal=sum(r['base']==0 and r['oracle']!=0 for r in group),
                    **{k:Counter(LABELS[r[k]] for r in group) for k in ('base','focus','oracle')})
    return dict(opening={k:Counter(first_labels[r['base']] for r in pre if r['observed']==i)
                         for i,k in enumerate(('omitted','wrong'))},
                early=expected['stops']['before_early'],reached=stage(links),identified=stage(good))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    verify=parser.parse_args().verify
    path=HERE/'availability.json'
    out=dict(design=q.sha((HERE/'availability.md').read_bytes()))
    torch.set_num_threads(1)
    for split in ('dev','test'):
        tag='reached-choices-'+split
        if verify:
            digest=q.load(path)[split]['manifest']
        else:
            q.setup(split)
            scorer=selector()
            with get_context('fork').Pool(12) as workers:
                raw=workers.map(measure,list(ledgers(split)),chunksize=5)
            rows=[dict(zip(OUTPUT,a,strict=True)) for a in raw]
            summarize(split,rows)
            digest=publish('toolVSS/'+tag+'-v1',OUTPUT,raw)
        rows=rows_from(tag,digest,OUTPUT)
        out[split]=dict(summarize(split,rows),manifest=digest)
        print(split,out[split],flush=True)
    if verify:
        assert q.load(path)==out
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')
