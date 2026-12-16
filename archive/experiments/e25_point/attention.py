"""Learn prefix attention on the same rehearsal data. No supplied copy decision at inference."""
import torch,random,time
from torch.nn import functional as F
from learn import base,root,archive,a,point_cache,blocks,save,json
from collections import Counter
from wirevm.point import AttentionPoint

def run():
    torch.set_num_threads(1)
    torch.manual_seed(371)
    path=base/'models/e25/pointwarm-3670/assistant.zip'
    cfg,state=archive.unpack(path)
    net=AttentionPoint()
    missing,extra=net.load_state_dict(state,strict=False)
    assert len(missing)==6 and not extra
    for k,p in net.named_parameters():p.requires_grad_(k in missing)
    net.to(a.DEVICE).eval()
    params=[p for p in net.parameters() if p.requires_grad]
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    opt=torch.optim.AdamW(params,lr=.0007,betas=(.9,.98),weight_decay=.04)
    manifest=json.loads((root.parent/'e18_topics/brief.json').read_text())
    stats=Counter()
    stats['initial']=point_cache.checksum(path)
    stats['trainable']=sum(p.numel() for p in params)
    trace=[]
    start=time.monotonic()
    for step,batch in enumerate(blocks(manifest,False,random.Random(37),base/'e18/batches'),1):
        x,rows,cols,actions,src=(t.to(a.DEVICE) for t in batch[:5])
        # Only training uses the wireVSS source labels. Skip ambiguous multi-source wires.
        latest=src.amax(-1)
        unique=((src<0)|(src==latest[:,None])).all(-1)
        assert (latest<=cols).all()
        stats.update(steps=1,items=len(x),target_wires=int(((actions[:,0]!=codec.ids[a.TURN])&(actions[:,0]!=codec.ids[a.SENT])).sum()),
                     copied=int(((latest>=0)&unique).sum()),skipped=int((~unique).sum()))
        opt.zero_grad(set_to_none=True)
        with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
            h=net.encode(x.float())
        logits=net.attention(h.float())[rows,cols]
        loss=F.cross_entropy(logits[unique],(latest+1)[unique])
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True)
        opt.step()
        stats['loss']+=loss.item()
        if step%500==0 or step==3670:
            trace.append(dict(steps=step,seconds=round(time.monotonic()-start,1),loss=stats['loss']/step))
            print(trace[-1],flush=True)
    assert step==3670 and stats['items']==73354
    save(net,'pointattention',dict(cfg,attention=True),step,dict(stats),trace)
if __name__=='__main__':run()
