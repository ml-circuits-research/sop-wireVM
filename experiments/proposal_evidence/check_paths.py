"""Verify the strict stopping point against the published trajectories before measuring any gain."""
from itertools import groupby
import math
from free_run import q,PLAN,KEYS,SEEDS,FIT,SEALED,value,serialize
from elicited import c,STOP,UNKNOWN,WRONG,EXACT
import grade_meaning as prior
from score_actions import rows_from,HEADER


def baseline(split):
    ref=rows_from('matched-interventions-'+split,q.load(c.HERE/'results.json')[split]['manifest'],HEADER)
    source=q.load(prior.OUTPUT)[split]
    suffix={}
    if source['manifest']:
        for r in rows_from('answer-interpretation-'+split,source['manifest'],prior.KEYS):
            if r['arm']==1 and not r['reverse']:
                seq=suffix.setdefault((r['dialogue'],r['seed']),[])
                assert len(seq)+1==r['position']
                seq.append([r[k] for k in prior.KEYS[-4:]])
    for (uid,width,paths),(other,it) in zip(prior.replayed(split,ref),groupby(ref,key=lambda t:t['dialogue']),strict=True):
        first=next(it)
        assert uid==other
        for i,seed in enumerate(SEEDS):
            base=paths[2*i]
            path=base[:1]+suffix.pop((uid,seed),base[1:])
            depth=first['depth']
            old=prior.grade(base,depth,width)[1] if depth else None
            for pos,(size,pick,kind,mask) in enumerate(path,1):
                if mask!=1<<(pos-1) or kind%4==3:
                    break
            status=STOP if not kind else UNKNOWN if kind%4!=3 else EXACT if mask else WRONG
            if depth:
                assert prior.grade(path,depth,width)[1]==status
            yield old,(uid,seed,depth,first['new'],pos,kind,status,size,pick),base[0][1]
    assert not suffix


def check(split,rows):
    sealed=q.load(SEALED)
    assert sealed['design']==PLAN and sealed['fit']==q.sha(FIT.read_bytes())
    assert sealed[split]['rows']==len(rows)
    assert sealed[split]['sha256']==q.sha(serialize([[r[k] for k in KEYS] for r in rows]))
    previous=[]
    for r,(old,ref,opening) in zip(rows,baseline(split),strict=True):
        assert tuple(r[k] for k in KEYS[:9])==ref,(r,ref)
        assert r['opening']==opening
        assert 0<=r['candidate']<r['menu'] and 0<=r['picked']<r['menu']
        if r['candidate']:
            assert r['position']>1 and r['kind'] in (0,3)
            assert r['picked'] in (0,r['candidate'])
            assert r['correct']==int(r['comparable'] and not r['defects'])
            assert r['roles'] and 0<=r['defects']<1<<r['roles']
            assert all(math.isfinite(value(r[k])) for k in KEYS[-2:])
            if r['picked']:
                assert r['status']==(EXACT if r['correct'] else WRONG)
        else:
            assert r['correct']==-1 and not any(r[k] for k in ('roles','comparable','defects',*KEYS[-2:]))
        previous.append(old)
    return previous
