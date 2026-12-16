"""One post-hoc deployment check of a compressed, read-only ensemble on earned observations."""
import argparse
import gzip
from itertools import groupby
import json
from multiprocessing import get_context
from zipfile import ZipFile

import numpy as np
import torch

from assess import contrast
from learn_choices import HERE,STORE,networks,q
from held_choices import load,names,pack,REL
from score_changes import rows_from,publish
from wirevm.tools.conditional_reads import ConditionalReads

BUNDLE = HERE.parents[1]/'models/toolVSS/conditional-reads.npz'
REF = ('dialogue','turn','due','transaction','new','previous_hidden')
HEADER = ('dialogue','reached','exact_calls','outcome')
PLAN = q.sha((HERE/'packaging.md').read_bytes())


def compress(path):
    parent = HERE.parent
    n=parent.parent/'models/toolVSS/shared-names.csv.gz'
    assert q.sha(n.read_bytes())==q.load(parent/'request_on_path/policy.json')['names']['sha256']
    boundary,upstream,table,_=load()
    weights=q.load(parent/'operation_changes/training.json')
    extra=dict(format=1,boundary=boundary,width=weights['width'],
               names=np.frombuffer(gzip.decompress(n.read_bytes()),np.uint8))
    with ZipFile(STORE.parent/'answer-interpretation/full.zip') as z:
        extra['phrases']=np.frombuffer(z.read('associations.csv'),np.uint8)
        extra['usage']=np.frombuffer(z.read('usage.csv'),np.uint8)
    for k,t in upstream[REL-1][0].state_dict().items():
        extra['revision.'+k]=t.numpy()
    members=[m for m in networks() if m.both]
    assert len(members)==3
    for i,net in enumerate(members):
        params=set(dict(net.named_parameters()))
        for k,t in net.state_dict().items():
            extra[f'{i}.{k}']=t.numpy().astype(np.float16 if k in params else np.float32)
    np.savez_compressed(path,**extra)
    live=ConditionalReads.load(path,None,None)
    assert live.table.entries==table.entries and live.table.uses==table.uses
    return dict(sha256=q.sha(path.read_bytes()),bytes=path.stat().st_size)


def observe(uid):
    turns=q.ds[uid]
    history=[]
    outcome=correct=0
    for j in range(0,len(turns),2):
        text=turns[j][0]
        history.append((text,q.syntax[text],None))
        d=runtime.propose(history)
        assert d is None or (d.complete and not d.projection.contract.transactional)
        action=(d.projection.contract.name,d.values) if d else None
        call=turns[j+1][1]
        if action!=(call[:2] if call else None):
            outcome=1 if action else 2
            break
        if action:
            correct+=1
        history.append(('',None,(*action,call[2]) if action else None))
    return uid,j//2+1,correct,outcome


def aggregate(split,rows):
    old=q.load(HERE.parent/'operation_changes/results.json')[split]
    ref=rows_from('operation-changes-'+split,old['manifest'],REF)
    compared=[]
    for item,(uid,group) in zip(rows,groupby(ref,lambda r:r['dialogue']),strict=True):
        assert item['dialogue']==uid
        steps=list(group)
        n=sum(s['due'] for s in steps)
        before=matched=0
        for k,r in enumerate(steps,1):
            code=r['previous_hidden']
            if code==7:
                matched+=1
            elif code==6:
                before=1
                break
            elif r['due']:
                before=2
                break
        after=item['outcome']
        end=item['reached']
        assert after in (0,1,2) and 0<end<=len(steps)
        assert item['exact_calls']==sum(r['due'] for r in steps[:end-int(bool(after))])
        assert after or end==len(steps)
        assert after!=2 or steps[end-1]['due']
        assert after or not any(r['transaction'] for r in steps)
        compared.append((before,after,matched,item['exact_calls'],n,steps[0]['new'],k,end))
    v=np.array(compared)
    status=v[:,:2]
    done=status==0
    bad=status==1
    multi=done&(v[:,4:5]>1)
    shared=done&(v[:,5:6]>0)
    balance=done.astype(int)-bad
    arrays=dict(hidden=done,hidden_multiple=multi,wrong_reads=bad,hidden_unseen=shared,
                hidden_calls=v[:,2:4],omitted=status==2,balance=balance,visits=v[:,6:8])
    if split=='soda':
        arrays=dict(proposals=bad)
    results={}
    for key,x in arrays.items():
        pair=x.sum(0).tolist()
        if key!='visits':
            assert pair[0]==old['read']['raw'][key][0]
        results[key]=dict(counts=pair,change=contrast(x[:,1].astype(int)-x[:,0]))
    if split!='soda':
        results['passed']=bool(results['hidden']['change'][0]>0 and results['balance']['change'][0]>0)
    return results


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    args=cli.parse_args()
    torch.set_num_threads(1)
    target=HERE/'package.json'
    artifact=STORE/BUNDLE.name
    if args.verify:
        metadata=q.load(target)['file']
    else:
        metadata=compress(artifact)
    report=dict(plan=PLAN,source=q.sha((HERE/'fit.json').read_bytes()),file=metadata)
    for split in pack.SPLITS:
        tag='conditional-reads-'+split
        if args.verify:
            digest=q.load(target)[split]['manifest']
        else:
            names.setup(split)
            runtime=ConditionalReads.load(artifact,q.policy,names.syntax.__getitem__)
            assert runtime.names.table==names.table.table
            with get_context('fork').Pool(15) as pool:
                rows=[(str(i) if split=='soda' else uid,*fields)
                      for i,(uid,*fields) in enumerate(pool.imap(observe,q.ds,chunksize=5))]
            aggregate(split,[dict(zip(HEADER,r,strict=True)) for r in rows])
            digest=publish('toolVSS/'+tag+'-v1',HEADER,rows)
        values=rows_from(tag,digest,HEADER)
        report[split]=dict(manifest=digest,**aggregate(split,values))
        print(split,report[split],flush=True)
    report['keep']=all(report[k]['passed'] for k in ('dev','test'))
    if args.verify:
        assert report==q.load(target)
    else:
        if report['keep']:
            BUNDLE.write_bytes(artifact.read_bytes())
        target.write_text(json.dumps(report,indent=2)+'\n')
    if report['keep']:
        assert q.sha(BUNDLE.read_bytes())==report['file']['sha256']
        ConditionalReads.load(BUNDLE,None,None)
