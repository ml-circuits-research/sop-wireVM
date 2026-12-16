"""Reuse only the causal stack. Discard every wireVSS field and pointer parameter."""
import torch,random,time,math
from learn import base,root,archive,a,PointVSA,point_cache,blocks,save,json
from binding import Unbinding
from collections import Counter

def run():
    torch.set_num_threads(1)
    torch.manual_seed(371)
    path=base/'models/e16/wave-22/mixed/assistant.zip'
    cfg,state=archive.unpack(path)
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    net=PointVSA(dropout=.1)
    shared={k:t for k,t in state.items() if k.startswith(('proj.','pos.','blocks.'))}
    missing,extra=net.load_state_dict(shared,strict=False)
    assert set(missing)=={'out.weight','out.bias'} and not extra
    net.to(a.DEVICE)
    unbind=Unbinding(codec,a.DEVICE)
    stop=torch.as_tensor(codec.control('end:turn'),device=a.DEVICE)
    opt=torch.optim.AdamW([{'params':[p for k,p in net.named_parameters() if k in shared],'lr':.00008},
                           {'params':net.out.parameters(),'lr':.0007}],betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
    manifest=json.loads((root.parent/'e18_topics/brief.json').read_text())
    stats=Counter()
    stats['initial']=point_cache.checksum(path)
    stats['shared_parameters']=sum(t.numel() for t in shared.values())
    trace=[]
    start=time.monotonic()
    for step,batch in enumerate(blocks(manifest,False,random.Random(37),base/'e18/batches'),1):
        x,rows,cols,actions=(t.to(a.DEVICE) for t in batch[:4])
        ends=actions[:,0]==codec.ids[a.TURN]
        stats.update(steps=1,items=len(x),target_wires=int((~ends & (actions[:,0]!=codec.ids[a.SENT])).sum()))
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
            loss=net.objective(x,rows,cols,ends,stop,lambda p:.05*unbind.loss(p,actions))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        stats['loss']+=loss.item()
        if step%500==0 or step==3670:
            trace.append(dict(steps=step,seconds=round(time.monotonic()-start,1),loss=stats['loss']/step))
            print(trace[-1],flush=True)
    assert step==3670 and stats['items']==73354
    save(net,'pointwarm',cfg,step,dict(stats),trace)
if __name__=='__main__':run()
