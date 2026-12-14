"""Give the endpoints of the SODA trajectory identical broad and focused assistant practice."""
import json,random,shutil,sys,subprocess,time
from hashlib import sha256
import torch
from extend import write
from prepare import root,base,cache,social
from wirevm import archive,assistant as a,distribution
from alignment import Aligned

def blocks(manifest,include_natural,rng,cache=cache):
    order=[]
    for name,src in manifest['sources'].items():
        if not include_natural and name not in social:continue
        for i in range(0,src['batches'],24):
            order.append((cache/name/f'{i//24:04d}.pt',min(24,src['batches']-i)))
    rng.shuffle(order)
    for j in range(0,len(order),10):
        groups=[]
        for path,count in order[j:j+10]:
            items=torch.load(path,map_location='cpu',weights_only=True)
            assert len(items)==count
            groups.extend(items)
        rng.shuffle(groups)
        yield from groups

def run(wave):
    models=base.parent/'models/e16'
    tag=f'wave-{wave:02d}'
    source=models/tag
    folder=root/tag
    manifest=json.loads((root/'batches.json').read_text())
    torch.manual_seed(37)
    rng=random.Random(37)
    cfg,weights=archive.unpack(source/'assistant.zip')
    assert cfg['epoch']==wave and cfg['pure'] and cfg['vocab']==json.loads((models/'current/vocab.json').read_text())
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    net=Aligned(cfg['width'],cfg['layers'],dropout=.1,pure=True).to(a.DEVICE)
    net.load_state_dict(weights)
    opt=torch.optim.AdamW(net.parameters(),lr=.00015,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
    report=dict(wave=wave,initial=sha256((source/'assistant.zip').read_bytes()).hexdigest(),seed=37,
                batches=sha256((root/'batches.json').read_bytes()).hexdigest(),phases=[])
    for stage,lr in [('mixed',.00015),('focused',.00008)]:
        start=time.monotonic()
        opt.param_groups[0]['lr']=lr
        loss_sum=steps=0
        for batch in blocks(manifest,stage=='mixed',rng):
            x=tuple(t.to(a.DEVICE) for t in batch)
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                loss=net.objective(x,codec.book)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            steps+=1
            loss_sum+=loss.item()
            if steps%400==0:print(tag,stage,steps,round(loss_sum/steps,4),round(time.monotonic()-start,1),flush=True)
        totals=manifest['totals']
        counts={k:totals['practice'][k]+(totals['responses'][k] if stage=='mixed' else 0)
                for k in ['batches','items','wires','circuits','target_wires','target_circuits']}
        assert steps==counts['batches']
        out=source/stage
        cfg['steps']+=steps
        archive.pack(out/'assistant.zip',net,int8=True,**cfg)
        shutil.copy(source/'decodeNL.zip',out/'decodeNL.zip')
        doc=distribution.build(out,out/'chat.zip')
        result=folder/stage
        result.mkdir(exist_ok=True)
        with (result/'browser.tmp').open('w') as f:
            subprocess.run([sys.executable,'browser/export.py',out/'chat.zip',out/'browser.zip'],stdout=f,check=True)
        report['phases'].append(dict(stage=stage,lr=lr,mean_batch_loss=round(loss_sum/steps,5),
                                     seconds=round(time.monotonic()-start,1),volume=counts,distribution=doc))
        write(folder/'adapt.json',report)
        (result/'browser.tmp').replace(result/'browser.json')
        print(tag,stage,counts,flush=True)

if __name__=='__main__':run(int(sys.argv[1]))
