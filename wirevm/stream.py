"""Streaming wireVSS pretraining. The only predictor inputs are compositional VSA points."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import random
import time

import torch
from torch.utils.data import DataLoader, IterableDataset, get_worker_info

from . import archive, corpus, reading
from .assistant import Assistant, Codec, DEVICE, pack_batch


def convert(turns):
    """Predict the next speaker in SODA, the assistant in chats, and whole documents in stories."""
    if turns[0]['role'].startswith('speaker'):
        first = turns[0]['role']
        return [dict(t,role='user' if t['role']==first else 'assistant') for t in turns]
    if len(turns)==1 and not turns[0]['role']:
        return [dict(turns[0],role='assistant')]
    return turns


def batches(examples, rng, batch):
    examples.sort(key=lambda x:len(x[0]))
    order = list(range(0,len(examples),batch))
    rng.shuffle(order)
    for i in order:
        yield pack_batch(examples[i:i+batch],device='cpu')


class Stream(IterableDataset):
    def __init__(self,names,schema,vocab,batch,seed,wait,cache=None):
        self.cache=cache
        self.names,self.schema,self.vocab = names,schema,vocab
        self.batch,self.seed,self.wait = batch,seed,wait

    def __iter__(self):
        info=get_worker_info()
        worker,count=(info.id,info.num_workers) if info else (0,1)
        for n in range(worker,len(self.names),count):
            name=self.names[n]
            if self.cache:
                from . import point_cache
                path,stats=point_cache.load(self.cache,name,self.schema,self.vocab)
                rng=random.Random(self.seed+n)
                with path.open('rb') as f:
                    for group in point_cache.unpack(f):
                        for batch in batches(group,rng,self.batch):
                            yield name,None,batch
                yield name,stats,None
                continue
            deadline=time.monotonic()+self.wait
            while not (corpus.folder(name)/'manifest.csv').exists():
                if time.monotonic()>deadline:
                    raise RuntimeError('missing shard '+name)
                time.sleep(4)
            rng=random.Random(self.seed+n)
            codec=Codec(self.schema,self.vocab,None,build_book=False)
            group=[]
            stats=Counter()
            for _,split,turns in corpus.load(name):
                if split!='train':
                    continue
                if not all(all(t['circuits']) for t in turns):
                    stats['incomplete']+=1
                    continue
                seq=convert(turns)
                if not any(t['role']=='assistant' for t in seq):
                    stats['no_target']+=1
                    continue
                stats['items']+=1
                stats['words']+=sum(len(t['text'].split()) for t in seq)
                group.extend(codec.chunks(seq))
                if len(group)>=192:
                    for batch in batches(group,rng,self.batch):
                        yield name,None,batch
                    group.clear()
            for batch in batches(group,rng,self.batch):
                yield name,None,batch
            yield name,dict(stats),None


def train(args):
    torch.manual_seed(args.seed)
    torch.set_num_threads(1)
    folder=args.models
    vocab=json.loads((folder/'vocab.json').read_text())
    schema=reading.declared_schema()
    codec=Codec(schema,vocab,None)
    net=Assistant(args.width,args.layers,args.dropout,pure=True).to(DEVICE)
    names=args.data.split(',')
    if len(set(names))!=len(names):
        raise ValueError('duplicate data source')
    opt=torch.optim.AdamW(net.parameters(),lr=args.lr,fused=DEVICE=='cuda',betas=(.9,.98),weight_decay=.04)
    report=dict(seed=args.seed,device=DEVICE,width=args.width,layers=args.layers,dropout=args.dropout,
                batch=args.batch,lr=args.lr,workers=args.workers,planned=names,vocabulary=len(vocab),
                parameters=sum(p.numel() for p in net.parameters()),episodes=[],latest={})
    step=0
    completed=set()
    totals=Counter()
    statefile=folder/'training.pt'
    if args.resume:
        state=torch.load(statefile,weights_only=True,map_location='cpu')
        ignored={'latest','episodes'}
        if args.allow_batch_change:ignored.add('batch')
        if any(state['report'][k]!=report[k] for k in report if k not in ignored) or state['schema']!=schema or state['vocab']!=vocab:
            raise ValueError('incompatible resume')
        net.load_state_dict(state['net'])
        opt.load_state_dict(state['opt'])
        step=state['step']
        report=state['report']
        if args.batch!=report['batch']:
            for prior in report['episodes']:prior.setdefault('batch',report['batch'])
            report['batch']=args.batch
        completed=set(state['completed'])
        totals.update(state['totals'])
        torch.set_rng_state(state['torch_rng'])
        if DEVICE=='cuda':
            torch.cuda.set_rng_state(state['cuda_rng'])
        del state
    elif statefile.exists():
        raise ValueError('existing training state, use --resume or another directory')
    start=time.monotonic()
    print('parameters',report['parameters'],'vocabulary',len(vocab),'shards',len(names),flush=True)
    def save():
        tmp=folder/'assistant.tmp'
        archive.pack(tmp,net,int8=True,architecture='assistant-v1',pure=True,schema=schema,vocab=vocab,
                     epoch=len(report['episodes']),steps=step,width=args.width,layers=args.layers,meaning=False)
        tmp.replace(folder/'assistant.zip')
        report['latest']=dict(totals,step=step,bytes=(folder/'assistant.zip').stat().st_size)
        tmp=folder/'training.tmp'
        torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),step=step,report=report,totals=dict(totals),
                        completed=sorted(completed),schema=schema,vocab=vocab,torch_rng=torch.get_rng_state(),
                        cuda_rng=torch.cuda.get_rng_state() if DEVICE=='cuda' else None),tmp)
        tmp.replace(statefile)
        tmp=args.report.with_suffix('.tmp')
        tmp.write_text(json.dumps(report,indent=2)+'\n')
        tmp.replace(args.report)
    # A checkpoint boundary covers all workers in a wave. Never replay a partial shard on resume.
    for epoch in range(args.epochs):
        for begin in range(0,len(names),args.workers):
            wave=names[begin:begin+args.workers]
            key=f'{epoch}/{begin}'
            if key in completed:continue
            dataset=Stream(wave,schema,vocab,args.batch,args.seed+epoch*len(names)+begin,args.wait,args.point_cache)
            loader=DataLoader(dataset,batch_size=None,num_workers=len(wave),multiprocessing_context='spawn',prefetch_factor=3)
            counts=Counter()
            samples={}
            loss_sum=0.
            t=time.monotonic()
            for name,stats,batch in loader:
                if stats is not None:
                    samples[name]=stats
                    counts.update(stats)
                    continue
                step+=1
                # Warm up, then decay slowly with observed updates, independently of corpus length.
                opt.param_groups[0]['lr']=args.lr*min(step/500,1.,math.sqrt(18000/step))
                x=tuple(a.to(DEVICE,non_blocking=True) for a in batch)
                opt.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16,enabled=DEVICE=='cuda'):
                    loss=net.objective(x,codec.book)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                loss_sum+=loss.item()
                counts['steps']+=1
                counts['positions']+=len(x[1])
                if step%200==0 or step==1:
                    print('progress',key,step,counts['positions'],round(loss_sum/counts['steps'],4),
                          round(time.monotonic()-start,1),flush=True)
            if set(samples)!=set(wave) or not counts['steps']:
                raise ValueError('incomplete wave')
            totals.update(counts)
            completed.add(key)
            report['episodes'].append(dict(key=key,sources=samples,seconds=round(time.monotonic()-t,2),
                loss=round(loss_sum/counts['steps'],5),**counts))
            if args.point_cache:
                report['episodes'][-1].update(batch=args.batch,point_cache=True)
            save()
            print('checkpoint',key,report['latest'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--data',required=True)
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--report',type=Path,required=True)
    ap.add_argument('--seed',type=int,default=37)
    ap.add_argument('--epochs',type=int,default=1)
    ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--batch',type=int,default=20)
    ap.add_argument('--dropout',type=float,default=.1)
    ap.add_argument('--lr',type=float,default=.0005)
    ap.add_argument('--width',type=int,default=384)
    ap.add_argument('--layers',type=int,default=6)
    ap.add_argument('--wait',type=int,default=1200)
    ap.add_argument('--resume',action='store_true')
    ap.add_argument('--allow-batch-change',action='store_true')
    ap.add_argument('--point-cache',type=Path)
    train(ap.parse_args())
