"""Separate simulator check when the very first request covers every pre-read field."""
import argparse
from multiprocessing import get_context
import json
import numpy as np
import torch

import replay_replies as r
from trace_access import PARENT,HEADER as OLD,episodes,q
from first_divergence import compare
from score_changes import rows_from,publish
from assess import contrast
from wirevm.tools.message_batch import observation
from wirevm.reading import Readings
from wirevm.tools.intervention import Interventions
from wirevm.tools.conditional_reads import ConditionalReads

MODES=r.ARMS[1:]
HEADER=('dialogue','prior_success','eligible','original','reverse','additional',
        *('all_'+m for m in MODES))
HERE=r.HERE


def complete_cache():
    """Precompute all required alternate surfaces with the same external reader."""
    texts=set()
    for uid,count in depth.items():
        if width[uid]!=count:
            continue
        parts=[]
        for i in range(1,count+1):
            text=q.ds[uid][2*i][0]
            parts.append((text,q.syntax[text]))
        for order in (parts,parts[::-1]):
            text,sop=observation(order)
            changes=r.actor.names.edits(text,sop,2)
            if changes:
                alt=r.actor.names.apply(text,changes)
                if alt not in r.names.syntax:
                    texts.add(alt)
    reader=Readings('rvss')
    assert reader.cache_key==q.load(HERE.parent/'first_operation/test.json')['readings']['reader']
    keys=sorted(texts)
    cache=dict(zip(keys,reader.read(keys,jobs=8),strict=True))
    print('additional surfaces',len(keys),q.sha(json.dumps(cache).encode()),flush=True)
    return cache


def propose(messages):
    text,sop=messages[1]
    changes=r.actor.names.edits(text,sop,2)
    extra=int(bool(changes) and r.actor.names.apply(text,changes) in added)
    pred=r.actor.propose([(messages[0][0],messages[0][1],None),('',None,None),
                          (text,sop,None)])
    return pred,extra


@torch.inference_mode()
def probe(uid):
    def message(j):
        text=q.ds[uid][2*j][0]
        return text,q.syntax[text]
    opening=message(0)
    decision,requests=r.choose([opening],[],MODES)
    count=depth[uid]
    wanted=[s.action for s in records[uid][:count]]
    matches=[int(m in requests and compare(requests[m],wanted)=='whole_remainder') for m in MODES]
    assert decision is None or not any(matches)
    allowed=int(width[uid]==count)
    answers=[-1,-1]
    additional=0
    if allowed and any(matches):
        assert len({(a.service,k) for a in wanted for k in a.fields})==sum(len(a.fields) for a in wanted)
        parts=[message(i+1) for i in range(count)]
        for j,ordered in enumerate((parts,parts[::-1])):
            pred,extra=propose([opening,observation(ordered)])
            additional+=extra
            if pred is None:
                answers[j]=0
            else:
                assert pred.complete and not pred.projection.contract.transactional
                answers[j]=1 if (pred.projection.contract.name,pred.values)==q.ds[uid][2*count+1][1][:2] else 2
    return (uid,int(uid in past),allowed,*answers,additional,*matches)


def collect(split):
    global width,records,past,depth,added
    r.names.setup(split)
    r.view=Interventions(q.source(split)[0],q.policy,3)
    bundle=HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
    assert q.sha(bundle.read_bytes())==q.load(PARENT)['file']['sha256']
    r.actor=ConditionalReads.load(bundle,q.policy,r.names.syntax.__getitem__)
    ledger=q.load(HERE.parent/'independent_requests/results.json')[split]
    width={}
    for row in rows_from('independent-requests-'+split,ledger['manifest'],('dialogue','width')):
        assert width.setdefault(row['dialogue'],row['width'])==row['width']
    prior=q.load(PARENT)[split]
    past={a['dialogue'] for a in rows_from('conditional-reads-'+split,prior['manifest'],OLD) if a['exact_calls']}
    records=dict(episodes(split))
    depth={v['dialogue']:v['depth'] for v in original(split) if v['depth']>=2 and v['uninterrupted']}
    added=complete_cache()
    r.names.syntax.update(added)
    with get_context('fork').Pool(12) as pool:
        return pool.map(probe,depth,chunksize=5)


def original(split):
    return rows_from('earned-replies-'+split,q.load(HERE/'results.json')[split]['manifest'],r.HEADER)


def summarize(split,rows):
    lookup={v['dialogue']:v for v in original(split) if v['depth']>=2 and v['uninterrupted']}
    assert list(lookup)==[row[0] for row in rows]
    prior,allowed,a,b,missing,*actions=np.array([v[1:] for v in rows],int).T
    assert np.array_equal((a>=0),(b>=0)) and np.array_equal(a>=0,(allowed==1)&np.any(actions,0))
    assert np.isin(missing,[0,1,2]).all() and (missing<=2*(a>=0)).all()
    old=q.load(HERE/'divergence.json')[split]
    assert old['n']==prior.sum()
    counts=dict(n=len(rows),allowed=int(allowed.sum()),new_surfaces=int(missing.sum()))
    differences=[]
    for m,x in zip(MODES,actions,strict=True):
        assert (x*prior).sum()==old[m]['opening']['whole_remainder']
        for v,k in zip(lookup.values(),x,strict=True):
            if k:
                assert v[m+'_obtained']==0 and v[m+'_end']==r.DIFFERENT
        legal=x&allowed
        good=legal&(a==1)&(b==1)
        wrong=legal&((a==2)|(b==2))
        differences.append(good)
        counts[m]=dict(asked=int(x.sum()),supported=int(legal.sum()),both=int(good.sum()),
                       just_one=int((legal&((a==1)^(b==1))).sum()),any_wrong=int(wrong.sum()),
                       previous_supported=int((legal*prior).sum()),previous_both=int((good*prior).sum()))
    # Also include all long dialogues with no eligible grouping as zero paired differences.
    n=q.load(HERE/'results.json')[split]['long']
    counts['coordinates_vs_previous']=contrast(np.pad(differences[2]-differences[0],(0,n-len(rows))))
    counts['coordinates_vs_exact']=contrast(np.pad(differences[2]-differences[1],(0,n-len(rows))))
    return counts


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    verify=cli.parse_args().verify
    torch.set_num_threads(1)
    if not verify:
        r.prior=tuple(r.earlier())[1]
        r.trained=r.models()
    path=HERE/'combined.json'
    result={}
    for split in ('dev','test'):
        tag='combined-replies-'+split
        if verify:
            digest=q.load(path)[split]['manifest']
        else:
            values=collect(split)
            summarize(split,values)
            digest=publish('toolVSS/'+tag+'-v1',HEADER,values)
        rows=rows_from(tag,digest,HEADER)
        result[split]=dict(manifest=digest,**summarize(split,[[v[k] for k in HEADER] for v in rows]))
        print(split,result[split],flush=True)
    if verify:
        assert q.load(path)==result
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
