"""Verify the four simultaneous paths and resample paired differences across dialogues."""
import argparse
import json
import numpy as np

from outcomes import fetch
from assess import contrast
from score_changes import publish,rows_from
from trace_access import PARENT,HEADER as OLD
from prepare_replies import openings
from replay_replies import (HERE,STORE,q,PLAN,HEADER,ARMS,SPLITS,COLUMNS,
                            CORRECT,WRONG,DIFFERENT,STOP)


def compare(values):
    x=values.astype(int)
    return dict(counts=x.sum(0).tolist(),extra_credit=contrast(x[:,3]-x[:,2]),
                exact_vs_previous=contrast(x[:,2]-x[:,1]),coordinates_vs_previous=contrast(x[:,3]-x[:,1]))


def social_overlap():
    pool=openings()
    assert q.sha(json.dumps(pool).encode())==q.load(HERE/'training.json')['social']
    seen={text for text,_ in pool.values()}
    manifest=q.load(HERE.parent/'e75_persona/sample.json')['sha']
    panel=[r['text'] for r in fetch('persona-sample',manifest)]
    assert len(panel)==5000
    return np.array([t in seen for t in panel])


def score(split,rows):
    prior=q.load(PARENT)[split]
    old=rows_from('conditional-reads-'+split,prior['manifest'],OLD)
    assert [r[0] for r in rows]==[r['dialogue'] for r in old]
    a=np.asarray([r[1:] for r in rows],dtype=int)
    depth,plain,new,tx,unbroken=a[:,:5].T
    steps,end,same,overlap=a[:,5:].reshape(len(rows),len(ARMS),len(COLUMNS)).transpose(2,0,1)
    done=end==CORRECT
    wrong=end==WRONG
    unsupported=end==DIFFERENT
    stop=end==STOP
    assert np.isin(end,[CORRECT,WRONG,DIFFERENT,STOP]).all()
    assert (overlap<=same).all() and (same<=unsupported).all()
    assert (steps>=0).all() and (steps<=plain[:,None]).all() and not steps[:,0].any()
    assert (done<=(steps==depth[:,None])).all() and not (done&tx[:,None]).any()
    assert not unsupported[:,0].any()
    # A matching operation must exist in the independent replay of this exact package.
    correct=np.array([r['exact_calls']>0 for r in old])
    assert (done<=correct[:,None]).all()
    assert (done[:,0]==((depth==0)&correct)).all()
    assert np.all((wrong&(steps==0))==wrong[:,:1])
    assert np.array_equal(wrong[:,0],np.array([r['reached']==1 and r['outcome']==1 for r in old]))
    metrics=dict(reads=wrong,unsupported=unsupported,stops=stop)
    base=dict(dialogues=len(rows))
    if split=='soda':
        shared=social_overlap()
        assert not done.any() and not steps.any()
        base['shared']=int(shared.sum())
        metrics.update(activation=~stop,activation_unshared=(~stop)&~shared[:,None])
    else:
        audit=q.load(HERE/'access.json')[split]
        assert int(correct.sum())==audit['correct_first']['total']
        assert int((correct&(depth>0)&(unbroken==1)).sum())==audit['correct_first']['plain_only']
        assert np.array_equal(unbroken,(depth==plain))
        assert (done<=unbroken[:,None]).all()
        base.update(needs=int((depth>=1).sum()),long=int((depth>=2).sum()),new=int(new.sum()),
                    long_plain=int(((depth>=2)&unbroken.astype(bool)).sum()),
                    possible_long=int(((depth>=2)&(unbroken==1)&correct).sum()))
        metrics.update(first=steps>=1,second=steps>=2,matched=steps,complete=done,
                       obtained=done&(steps>=1),multiple=done&(steps>=2),
                       unseen=done&new[:,None].astype(bool),
                       unseen_after=done&(steps>=1)&new[:,None].astype(bool),
                       unsupported_same=same,unsupported_overlap=overlap,
                       previous_full_prefix=done&np.array([r['outcome']==0 for r in old])[:,None])
    return dict(**base,**{k:compare(v) for k,v in metrics.items()})


def run(verify):
    sealed=q.load(HERE/'sealed.json')
    assert sealed['plan']==PLAN and sealed['columns']==list(HEADER)
    assert sealed['fit']==q.sha((HERE/'fit.json').read_bytes()) and sealed['parent']==q.sha(PARENT.read_bytes())
    target=HERE/'results.json'
    report=dict(order=list(ARMS),replay=q.sha((HERE/'sealed.json').read_bytes()))
    for split in SPLITS:
        tag='earned-replies-'+split
        if verify:
            digest=q.load(target)[split]['manifest']
        else:
            blob=(STORE/(split+'.json')).read_bytes()
            assert q.sha(blob)==sealed[split]['sha256']
            rows=json.loads(blob)
            score(split,rows)
            digest=publish('toolVSS/'+tag+'-v1',HEADER,rows)
        data=rows_from(tag,digest,HEADER)
        rows=[[r[col] for col in HEADER] for r in data]
        assert len(rows)==sealed[split]['n']
        assert q.sha(json.dumps(rows,separators=(',',':')).encode())==sealed[split]['sha256']
        report[split]=dict(manifest=digest,**score(split,rows))
        print(split,{k:v['counts'] if isinstance(v,dict) else v for k,v in report[split].items()},flush=True)
    report['supported']=all(d['multiple']['extra_credit'][1]>0 and d['complete']['extra_credit'][0]>=0
                            for d in (report['dev'],report['test']))
    for i in (2,3):
        report[ARMS[i]+'_progress']=(all(report[s]['obtained']['counts'][i]>report[s]['obtained']['counts'][1]
                                         for s in SPLITS[:2]) and
                                     report['soda']['activation']['counts'][i]<report['soda']['activation']['counts'][1])
    if verify:
        assert q.load(target)==report
    else:
        target.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--verify',action='store_true')
    run(p.parse_args().verify)
