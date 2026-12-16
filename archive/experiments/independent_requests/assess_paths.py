"""Verify earned sources and distinguish historical from conditional coverage."""
import argparse
from collections import defaultdict
from itertools import groupby
import json

import numpy as np

from simulate import HERE,STORE,PLAN,ARMS,ORDERS,SPLITS,SEALED,FIT,c,q
from measure import paired
from score_actions import action_type,HEADER,publish,rows_from

RESULT = HERE/'results.json'
KEYS = ('dialogue','width','policy','reverse','position','actions','choice','kind','sources')
STOP,UNKNOWN,WRONG,EXACT=range(4)


def export(paths,old):
    for (uid,_),(n,traces) in zip(groupby(old,key=lambda r:r['dialogue']),paths,strict=True):
        for j,path in enumerate(traces):
            for i,step in enumerate(path):
                yield (uid,n,j//2,j%2,i,*step)


def audit(trace,ref,width,control):
    depth=ref[0]['depth']
    consumed=0
    changed=combined=False
    steps=[]
    strict=None
    assert width==0 or 2<=width<depth
    for i,(count,pick,kind,mask) in enumerate(trace):
        assert 0<=pick<count and kind in (0,1,3,6,7) and (kind==0)==(pick==0)
        assert 0<=mask<1<<max(1,depth) and consumed&mask==0
        if not changed:
            r=ref[i]
            assert count==r['size'] and kind==action_type(r,pick)
            if control:
                assert pick==r['memory']
            hit=pick>0 and pick==r['target']
            assert hit==(mask==1<<i)
            if not hit:
                strict=STOP if not pick else WRONG if kind%4==3 else UNKNOWN
        if mask:
            if mask>>width:
                assert consumed+1==mask
            else:
                assert kind==1 and mask.bit_count()<=3
            if kind%4==3:
                assert mask==1<<(depth-1) and i==len(trace)-1
                if kind==7:
                    assert i and trace[i-1][2]==6
            else:
                assert kind in (1,6) and i<len(trace)-1
            changed |= mask!=1<<i
            combined |= mask.bit_count()>1
            consumed |= mask
        else:
            assert i==len(trace)-1
        steps.append(mask)
    final_kind=trace[-1][2]
    if steps[-1]:
        assert consumed==(1<<depth)-1 and final_kind%4==3
        result=EXACT
    else:
        result=STOP if final_kind==0 else WRONG if final_kind%4==3 else UNKNOWN
    if strict is None:
        assert result==EXACT and not changed
        strict=EXACT
    assert not changed or strict==UNKNOWN
    return dict(result=result,strict=strict,combined=combined,changed=changed,first=bool(steps[0]),
                historical_first=steps[0]==1,terminal=final_kind,opening=trace[0][2],
                obtained=consumed.bit_count()-int(result==EXACT))


def summarize(split,data,old,meta):
    samples=defaultdict(list)
    raw=[]
    def add(k,values):
        assert len(values)==2
        samples[k].append(list(map(int,values)))
    for (uid,it),(other,prior) in zip(groupby(data,key=lambda r:r['dialogue']),
                                     groupby(old,key=lambda r:r['dialogue']),strict=True):
        assert uid==other
        ref=list(prior)
        episode=list(it)
        n=episode[0]['width']
        depth=ref[0]['depth']
        assert all(x['width']==n for x in episode)
        traces=[]
        info=[]
        for j,((policy,rev),rows) in enumerate(groupby(episode,key=lambda r:(r['policy'],r['reverse']))):
            assert (policy,rev)==(j//2,j%2)
            path=[]
            for i,r in enumerate(rows):
                assert r['position']==i
                path.append([r['actions'],r['choice'],r['kind'],r['sources']])
            traces.append(path)
            info.append(audit(path,ref,n,policy==0))
        assert len(traces)==4
        raw.append((n,traces))
        for j in (0,2):
            assert info[j]['strict']==info[j+1]['strict']
            assert traces[j][0]==traces[j+1][0]
            if not info[j]['combined']:
                assert traces[j]==traces[j+1]
        forward=info[::2]
        backward=info[1::2]
        add('opening_contact',[r['opening']>0 for r in forward])
        add('opening_operation',[r['opening']%4==3 for r in forward])
        add('opening_question',[r['opening']%4 in (1,2) for r in forward])
        if split=='soda':
            continue
        robust=[a['result']==b['result']==EXACT for a,b in zip(forward,backward)]
        exact=[a['strict']==EXACT for a in forward]
        for j in range(2):
            assert not exact[j] or robust[j]
        add('robust',robust)
        add('historical',exact)
        add('alternative',[ok and not h for ok,h in zip(robust,exact)])
        add('historical_wrong',[a['strict']==WRONG for a in forward])
        add('historical_unknown',[a['strict']==UNKNOWN for a in forward])
        add('historical_stopped',[a['strict']==STOP for a in forward])
        for label,subset in zip(ORDERS,(forward,backward)):
            for code,k in enumerate(('stopped','unknown','wrong','exact')):
                add(label+'_'+k,[a['result']==code for a in subset])
            add(label+'_wrong_transaction',[a['result']==WRONG and a['terminal']==7 for a in subset])
        add('outcome_changed',[a['result']!=b['result'] for a,b in zip(forward,backward)])
        add('success_changed',[(a['result']==EXACT)!=(b['result']==EXACT) for a,b in zip(forward,backward)])
        add('used_alternative',[a['changed'] for a in forward])
        add('used_merged',[a['combined'] for a in forward])
        add('merged_robust',[ok and a['combined'] for ok,a in zip(robust,forward)])
        if n:
            add('eligible',robust)
        if ref[0]['new']:
            add('unseen',robust)
            add('unseen_historical',exact)
        if depth>=2:
            add('intervention',robust)
            add('intervention_historical',exact)
        if depth>=3:
            add('long',robust)
            add('long_historical',exact)
            add('long_first',[a['first'] for a in forward])
            add('long_historical_first',[a['historical_first'] for a in forward])
            add('long_earned_two',[a['obtained']>=2 for a in forward])
            add('long_wrong',[a['result']==WRONG for a in forward])
            add('long_unknown',[a['result']==UNKNOWN for a in forward])
            add('long_stop',[a['result']==STOP for a in forward])
    blob=json.dumps(raw,separators=(',',':')).encode()
    assert len(raw)==meta['episodes'] and q.sha(blob)==meta['sha256']
    result={}
    for key,values in samples.items():
        x=np.array(values,dtype=int)
        result[key]=dict(n=len(x),totals=x.sum(0).tolist(),change=paired(x[:,1]-x[:,0]))
    pri=q.load(c.HERE/'results.json')[split]
    checks=dict(opening_contact='opening_contact',opening_operation='opening_operation',opening_question='opening_question')
    if split!='soda':
        checks.update(historical='all',long_historical='two_or_more',historical_wrong='wrong_call',
                      historical_unknown='other_question',historical_stopped='stopped',
                      intervention_historical='one_or_more',long_historical_first='earned_first_on_long')
    for k,original in checks.items():
        assert result[k]['totals'][0]==pri[original]['totals'][1]
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    sealed=q.load(SEALED)
    assert sealed['protocol']==PLAN and sealed['fit']==q.sha(FIT.read_bytes())
    assert sealed['arms']==list(ARMS) and sealed['orders']==list(ORDERS)
    output=dict(protocol=PLAN,sealed=q.sha(SEALED.read_bytes()),arms=list(ARMS))
    for split in SPLITS:
        name='independent-requests-'+split
        ref=q.load(c.HERE/'results.json')[split]
        old=rows_from('matched-interventions-'+split,ref['manifest'],HEADER)
        if verify:
            digest=q.load(RESULT)[split]['manifest']
        else:
            raw=list(export(q.load(STORE/(split+'.json')),old))
            summarize(split,[dict(zip(KEYS,r,strict=True)) for r in raw],old,sealed[split])
            digest=publish('toolVSS/'+name+'-v1',KEYS,raw)
        stats=summarize(split,rows_from(name,digest,KEYS),old,sealed[split])
        output[split]=dict(stats,manifest=digest)
        print(split,{k:r['totals'] for k,r in stats.items()},flush=True)
    if verify:
        assert q.load(RESULT)==output
    else:
        RESULT.write_text(json.dumps(output,indent=2)+'\n')
