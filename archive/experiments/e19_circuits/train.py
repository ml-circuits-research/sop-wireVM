"""Full-turn VSA learning. No text, vocabulary or action labels enter the optimizer."""
import argparse,hashlib,json,math,os,shutil,time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from wirevm import archive,reading
from wirevm.circuit import CircuitVSS
from wirevm.vss import DEVICE
from cache import folder,names,social,source,signature,previous
from recovery import root,base,work,write


class Module:
    def __init__(self, directory, name, version, device=DEVICE):
        prefix=directory/name
        meta=json.loads(prefix.with_suffix('.json').read_text())
        assert version==meta['version'] and source(name)==meta['source']
        vectors=np.fromfile(prefix.with_suffix('.bin'),dtype=np.int8)
        assert hashlib.sha256(vectors).hexdigest()==meta['sha256']
        self.points=torch.from_numpy(vectors.reshape(meta['unique'],meta['dim'])).to(device)
        with np.load(prefix.with_suffix('.npz')) as f:
            self.roles=f['roles']
            self.index=f['lookup']
            self.offsets=f['offsets']
        self.stats=meta['stats']
        assert len(self.offsets)-1==self.stats['items'] and (self.roles==1).sum()==self.stats['target_turns']

    def batches(self, batch, rng):
        lengths=np.diff(self.offsets)
        order=rng.permutation(len(lengths))
        order=order[np.argsort(lengths[order],kind='stable')]
        for start in rng.permutation(np.arange(0,len(order),batch)):
            ids=order[start:start+batch]
            ticks=np.arange(lengths[ids].max())
            mask=ticks[None,:]<lengths[ids,None]
            where=np.where(mask,self.offsets[ids,None]+ticks[None,:],0)
            roles=self.roles[where]
            b,t=((roles==1)&mask).nonzero()
            if not len(t):raise ValueError('no assistant turns')
            dev=self.points.device
            ix,speaker,row,col=(torch.as_tensor(a,device=dev) for a in (self.index[where],roles,b,t))
            # Padding reads a safe index. All pad positions follow the final target and carry no loss.
            yield self.points[ix].float()/24,speaker,(row,col)


def objective(pred,target,mode):
    a=F.normalize(pred,dim=-1)
    b=F.normalize(target,dim=-1)
    cos=(a*b).sum(-1)
    if mode=='cosine':
        return 1-cos.mean(),cos
    if mode=='distance':
        # Unsquared chord distance on the unit sphere. The cosine loss above is half
        # the squared chord distance. Only the objective changes between runs.
        return torch.linalg.vector_norm(a-b,dim=-1).mean(),cos
    if mode=='contrast':
        # Equal targets can be legitimate in multiple dialogues.
        logits=a@b.T/.04
        with torch.no_grad():
            positive=(b@b.T)>.99999
        loss=logits.logsumexp(-1)-logits.masked_fill(~positive,-torch.inf).logsumexp(-1)
        return loss.mean(),cos
    raise ValueError(mode)


def plan(epochs,limit):
    # Match the original module ordering in pass one. Shuffle within every length bucket.
    for epoch in range(epochs):
        for j in range(0,limit,4):
            yield f'base-{epoch+1}-{1+j//4:02d}',names[j:min(limit,j+4)]
    yield 'mixed',['selected']+social
    yield 'focused',social


def run(args, focused_passes=1):
    torch.manual_seed(args.seed)
    torch.set_num_threads(1)
    rng=np.random.default_rng(args.seed)
    config=dict(dim=args.dim,width=args.width,layers=args.layers,context=args.context,dropout=args.dropout)
    net=CircuitVSS(**config).to(DEVICE)
    from stage import directories
    output=base/'models/e19'/args.name
    dest=root/args.name
    output.mkdir(exist_ok=True,parents=True)
    dest.mkdir(exist_ok=True,parents=True)
    version=signature(args.dim,reading.declared_schema())
    opt=torch.optim.AdamW(net.parameters(),lr=args.lr,betas=(.9,.98),weight_decay=.04,fused=DEVICE=='cuda')
    schedule=list(plan(args.epochs,args.modules))
    schedule.extend((f'practice-{i:02d}',social) for i in range(2,focused_passes+1))
    info=dict(arguments=vars(args),version=version,parameters=sum(p.numel() for p in net.parameters()),
              device=DEVICE,stages=[])
    state=output/'resume.pt'
    step=0
    if state.exists():
        checkpoint=torch.load(state,map_location='cpu',weights_only=True)
        info['stages']=checkpoint['info']['stages']
        if info!=checkpoint['info']:raise ValueError('incompatible resume')
        net.load_state_dict(checkpoint['net'])
        opt.load_state_dict(checkpoint['opt'])
        step=checkpoint['step']
        rng.bit_generator.state=checkpoint['rng']
        torch.set_rng_state(checkpoint['cpu'])
        if DEVICE=='cuda':torch.cuda.set_rng_state(checkpoint['gpu'])
        del checkpoint
    print(args.name,info['parameters'],DEVICE,step,flush=True)
    remaining=schedule[len(info['stages']):]
    for label,group,directory in directories(remaining,args.dim,args.staged,8192):
        t0=time.monotonic()
        stats=Counter()
        total=cos_sum=seen=steps=loading=0
        # Interleave source batches in the adaptation phases.
        streams=[]
        for name in group:
            begin=time.monotonic()
            module=Module(directory,name,version)
            streams.append(iter(module.batches(args.batch,rng)))
            stats.update(module.stats)
            loading+=time.monotonic()-begin
        while streams:
            idx=int(rng.integers(len(streams)))
            item=next(streams[idx],None)
            if item is None:
                streams.pop(idx)
                continue
            points,roles,ids=item
            factor=.2 if label.startswith('practice-') else {'mixed':.4,'focused':.2}.get(label,1.)
            opt.param_groups[0]['lr']=args.lr*min(1.,(step+1)/args.warmup)*factor
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=DEVICE=='cuda'):
                pred,target=net.supervised(points,roles,ids)
            loss,cos=objective(pred,target,args.loss)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            total+=loss.detach().item()*len(cos)
            cos_sum+=cos.detach().sum().item()
            steps+=1
            step+=1
            seen+=len(cos)
            if step%200==0:
                print(label,step,seen,round(cos_sum/seen,4),round(time.monotonic()-t0,2),flush=True)
        assert seen==stats['target_turns']
        tag=dict(stage=label,sources=group,steps=steps,step=step,counts=stats,
                 loss=round(total/seen,6),cosine=round(cos_sum/seen,6),
                 seconds=round(time.monotonic()-t0,2),loading=round(loading,2))
        if label in ('mixed','focused','practice-02','practice-04','practice-08','practice-12','practice-16') or group[-1]==names[args.modules-1] or label.endswith(('-10','-22')):
            path=output/(label+'.zip')
            archive.pack(path,net,int8=True,architecture='circuitVSS-reply',config=config,stage=label,step=step)
            tag.update(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        info['stages'].append(tag)
        torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),step=step,info=info,
                        rng=rng.bit_generator.state,cpu=torch.get_rng_state(),
                        gpu=torch.cuda.get_rng_state() if DEVICE=='cuda' else None),state.with_suffix('.tmp'))
        state.with_suffix('.tmp').replace(state)
        write(dest/'train.json',info)
        print('saved',label,stats['wires'],seen,tag['cosine'],tag['seconds'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('name')
    for arg,default in dict(seed=37,dim=8192,width=512,layers=6,context=128,dropout=.1,
                            batch=128,lr=.0004,warmup=300,epochs=1,modules=len(names)).items():
        p.add_argument('--'+arg,type=type(default),default=default)
    p.add_argument('--staged',type=int,default=0)
    p.add_argument('--loss',choices=['cosine','distance','contrast'],default='cosine')
    args=p.parse_args()
    if args.staged and (args.dim==8192 or args.modules!=len(names)):
        p.error('staged projection requires another dimension and the full source plan')
    run(args)
