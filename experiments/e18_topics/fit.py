"""Paired short-answer experiment from the very same quantized mixed checkpoint."""
import sys,json,random,time,subprocess,shutil
from hashlib import sha256
import torch
from questions import root,prev,base,write,social
from adapt import blocks,Aligned,a,archive,distribution,cache

def run(wave,variant):
    assert variant in ('brief','control')
    config=root/'brief.json' if variant=='brief' else prev/'batches.json'
    batches=base.parent/'e18/batches' if variant=='brief' else cache
    sources=json.loads(config.read_text())['sources']
    volume={k:sum(sources[name][k] for name in social) for k in ('items','wires','target_wires','turn_ends','batches')}
    seed=37
    torch.manual_seed(seed)
    rng=random.Random(seed)
    torch.set_num_threads(1)
    source=base.parent/f'models/e16/wave-{wave}/mixed'
    path=base.parent/f'models/e18/wave-{wave}'/variant
    dest=root/f'wave-{wave}'
    dest.mkdir(parents=True,exist_ok=True)
    path.mkdir(parents=True,exist_ok=True)
    cfg,state=archive.unpack(source/'assistant.zip')
    net=Aligned(cfg['width'],cfg['layers'],dropout=.1,pure=True).to(a.DEVICE)
    net.load_state_dict(state)
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    opt=torch.optim.AdamW(net.parameters(),lr=.00008,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
    start=time.monotonic()
    losses=0
    for n,batch in enumerate(blocks(dict(sources=sources),False,rng,batches),1):
        x=tuple(t.to(a.DEVICE) for t in batch)
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
            loss=net.objective(x,codec.book)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        losses+=float(loss.detach())
        if not n%400:print(variant,n,losses/n,round(time.monotonic()-start,1),flush=True)
    assert n==volume['batches']==3670 and volume['items']==73354
    cfg['steps']+=n
    archive.pack(path/'assistant.zip',net,int8=True,**cfg)
    shutil.copy(source/'decodeNL.zip',path/'decodeNL.zip')
    package=distribution.build(path,path/'chat.zip')
    portable=json.loads(subprocess.check_output([sys.executable,'browser/export.py',path/'chat.zip',path/'browser.zip']))
    result=dict(seed=seed,variant=variant,volume=volume,initial=sha256((source/'assistant.zip').read_bytes()).hexdigest(),
                batches=sha256(config.read_bytes()).hexdigest(),loss=losses/n,seconds=round(time.monotonic()-start,1),
                distribution=package,portable=portable)
    write(dest/f'{variant}.json',result)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2])
