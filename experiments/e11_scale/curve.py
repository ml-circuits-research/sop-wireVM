"""Compare checkpoints on identical unseen exchanges. Confidence intervals resample conversations."""
from pathlib import Path
import argparse
import csv
import json
import random
import re
import time
import numpy as np
import torch
from torch.nn import functional as F
from wirevm import assistant as a, corpus
from wirevm.stream import convert
from wirevm.converse import Chat,read_turns

root=Path(__file__).parent


def panel(name,codec,n):
    pool=[]
    for uid,split,ts in corpus.load(name):
        if split!='test' or not all(all(t['circuits']) for t in ts):continue
        seq=convert(ts)
        for i,t in enumerate(seq):
            if i and t['role']=='assistant' and seq[i-1]['role']=='user' and len(re.findall(r'\w+',seq[i-1]['text']))>=4:
                pool.append((uid,seq[:i+1]))
                break
    rng=random.Random(37)
    items=rng.sample(pool,min(n,len(pool)))
    out=[]
    for uid,seq in items:
        size=len(list(codec.rows(seq[:-1])))
        for x,y in codec.chunks(seq,score_from=size):
            out.append((uid,x,y))
    return out


@torch.inference_mode()
def predict(net,codec,items):
    result={}
    for i in range(0,len(items),12):
        group=items[i:i+12]
        x,rows,cols,acts,src=a.pack_batch([(x,y) for _,x,y in group])
        h=net.encode(x.float())
        q=net.state(h[rows,cols])[None]
        out,_=net.fields(codec.book[F.pad(acts[:,:-1].clamp_min(0),(1,0))],q)
        mask=acts>=0
        targets=acts[mask]
        logits=net.scores(out[mask],codec.book)
        loss=F.cross_entropy(logits,targets,reduction='none')
        hits=torch.ones_like(mask)
        hits[mask]=(logits.argmax(1)==targets)&(targets!=codec.ids[a.UNKNOWN])
        del logits
        pointer,k=(src>=0).nonzero(as_tuple=True)
        extra=torch.zeros_like(acts,dtype=out.dtype)
        if len(pointer):
            keys=net.source(h)[rows[pointer]]
            query=net.copy(out[pointer,k])
            scores=(keys*query[:,None]).sum(-1)/96**.5
            scores.masked_fill_(torch.arange(h.shape[1],device=h.device)[None]>cols[pointer,None],-torch.inf)
            hits[pointer,k]&=scores.argmax(1)==src[pointer,k]
            extra[pointer,k]=F.cross_entropy(scores,src[pointer,k],reduction='none')
        extra[mask]+=loss
        wires=(mask.sum(1)>1)
        label_n=mask.sum(1)+(src>=0).sum(1)
        stats=torch.stack([extra.sum(1),label_n,wires & hits.all(1),wires],dim=1)
        for b,(uid,_,_) in enumerate(group):
            vals=stats[rows==b].sum(0).cpu().numpy()
            result[uid]=result.get(uid,0)+vals
    return result


def summarize(rows,previous=None):
    values=np.array(list(rows.values()),dtype='d')
    def metrics(x):
        counts=x.sum(axis=-2)
        return np.stack([counts[...,0]/counts[...,1],100*counts[...,2]/counts[...,3]],axis=-1)
    totals=values.sum(0)
    current=metrics(values)
    summary=dict(conversations=len(rows),decisions=int(totals[1]),nll=round(current[0],5),
                 wire_correct=int(totals[2]),wires=int(totals[3]),wire_pct=round(current[1],3))
    if previous is not None:
        old=np.array([previous[k] for k in rows],dtype='d')
        rng=np.random.default_rng(37)
        pick=rng.integers(len(old),size=(2000,len(old)))
        baseline=metrics(old[pick])
        delta=metrics(values[pick])-baseline
        improvements=np.stack([-100*delta[:,0]/baseline[:,0],delta[:,1]],1)
        summary['paired_95pct_nll_reduction_percent_and_wire_gain_pp']=np.quantile(improvements,[.025,.975],axis=0).round(3).tolist()
    return summary


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--waves',type=int,default=12)
    ap.add_argument('--count',type=int,default=192)
    args=ap.parse_args()
    shards=['everyday-spacy-v1','soda-spacy-v1']
    panels={}
    history={}
    log=[]
    for wave in range(1,args.waves+1):
        folder=args.models/('vsa-scale-'+str(wave))
        deadline=time.monotonic()+1800
        while not (root/f'wave-{wave}'/'package.json').exists() or not (folder/'decodeNL.zip').exists():
            if time.monotonic()>deadline: raise RuntimeError('missing checkpoint '+str(wave))
            time.sleep(5)
        codec,net,index=a.load(folder)
        assert wave==index
        if not panels:
            panels={s:panel(s,codec,args.count) for s in shards}
        plan=json.loads((root/'train.json').read_text())['episodes'][:wave]
        row=dict(wave=wave,words=sum(x['words'] for x in plan),items=sum(x['items'] for x in plan))
        for name,items in panels.items():
            results=predict(net,codec,items)
            row[name]=summarize(results,history.get(name))
            history[name]=results
        print(row,flush=True)
        log.append(row)
        tmp=root/'curve.tmp'
        tmp.write_text(json.dumps(log,indent=2)+'\n')
        tmp.replace(root/'curve.json')
