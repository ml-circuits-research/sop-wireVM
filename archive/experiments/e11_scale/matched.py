"""Compare pretraining volumes after identical exposure to the eight dialogue exercise modules."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import shutil
import time
import torch
from wirevm import archive, assistant, corpus, distribution
from wirevm.stream import batches
from free import replay
from opening import prompts, evaluate

root=Path(__file__).parent
seed=37


def prepare(codec, sources):
    examples=[]
    stats=Counter()
    for name in sources:
        if not name.startswith('dialogue-'):
            raise ValueError('expected only dialogue modules')
        for _,split,ts in corpus.load(name):
            if split!='train' or not all(all(t['circuits']) for t in ts):
                continue
            stats['items']+=1
            stats['words']+=sum(len(t['text'].split()) for t in ts)
            examples.extend(codec.chunks(ts))
    rng=random.Random(seed)
    rng.shuffle(examples)
    groups=list(batches(examples,rng,20))
    stats['positions']=sum(len(g[1]) for g in groups)
    return stats,groups


def train(wave,folder,codec,groups,metadata,epochs,*,predictor=assistant.Assistant,lr=.00025):
    torch.manual_seed(seed)
    source=folder/f'vsa-scale-{wave}'
    cfg,weights=archive.unpack(source/'assistant.zip')
    assert cfg['pure'] and cfg['epoch']==wave and cfg['vocab']==codec.vocab
    net=predictor(cfg['width'],cfg['layers'],dropout=.1,pure=True).to(assistant.DEVICE)
    net.load_state_dict(weights)
    opt=torch.optim.AdamW(net.parameters(),lr=lr,betas=(.9,.98),weight_decay=.04,fused=assistant.DEVICE=='cuda')
    rng=random.Random(seed)
    log=dict(**metadata,seed=seed,lr=lr,batch=20,pretrain_wave=wave,epochs=epochs,
             initial=sha256((source/'assistant.zip').read_bytes()).hexdigest(),loss=[])
    for epoch in range(epochs):
        total=0.
        order=list(range(len(groups)))
        rng.shuffle(order)
        for i in order:
            batch=tuple(t.to(assistant.DEVICE) for t in groups[i])
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=assistant.DEVICE=='cuda'):
                loss=net.objective(batch,codec.book)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            total+=loss.detach().item()
        log['loss'].append(round(total/len(groups),5))
        print(wave,epoch+1,log['loss'][-1],flush=True)
    out=folder/f'matched-{wave}'
    cfg.update(matched_epochs=epochs,steps=cfg['steps']+epochs*len(groups))
    archive.pack(out/'assistant.zip',net,int8=True,**cfg)
    shutil.copy(source/'decodeNL.zip',out/'decodeNL.zip')
    bundle=folder/f'chat-matched-{wave}.zip'
    return log,bundle,out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--waves',type=int,nargs='+',default=[1,4,6,8,9])
    ap.add_argument('--epochs',type=int,default=2)
    args=ap.parse_args()
    sources=json.loads((root/'train.json').read_text())['planned'][-8:]
    codec,_,_=assistant.load(args.models/'vsa-scale-1')
    stats,groups=prepare(codec,sources)
    print(stats,flush=True)
    items=list(prompts())
    for wave in args.waves:
        report=root/f'matched-{wave}'
        if (report/'opening.json').exists(): continue
        deadline=time.monotonic()+1800
        while not (root/f'wave-{wave}'/'package.json').exists():
            if time.monotonic()>deadline: raise RuntimeError('missing checkpoint')
            time.sleep(5)
        report.mkdir(exist_ok=True)
        log,bundle,out=train(wave,args.models,codec,groups,dict(stats,sources=sources),args.epochs)
        log['distribution']=distribution.build(out,bundle)
        for name,doc in [('train',log),('short',replay(bundle)),('opening',evaluate(bundle,items))]:
            (report/(name+'.json')).write_text(json.dumps(doc,indent=2)+'\n')
        print('done',wave,flush=True)
