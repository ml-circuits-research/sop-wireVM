"""Localize the instruction effect by restarting from E18 without a SODA-only prefix."""
from collections import Counter
import json,random,torch,sys
from train import base,source,root,knowledge,samples,batches,save,Aligned,archive,a
sys.path.insert(0,str(root.parent/'e16_transfer'))
from adapt import blocks

def run():
    torch.set_num_threads(1)
    cfg,state=archive.unpack(source/'assistant.zip')
    assert cfg['pure']
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    net=Aligned(cfg['width'],cfg['layers'],dropout=.1,pure=True).to(a.DEVICE)
    rows=list(samples(knowledge,codec))
    volume=Counter()
    qa=list(batches(rows,random.Random(37),codec,volume))
    assert volume['items']==6402
    rehearsal=json.loads((root.parent/'e18_topics/brief.json').read_text())
    iterator=blocks(rehearsal,False,random.Random(37),base.parent/'e18/batches')
    social=[next(iterator) for _ in qa]
    for tag,study in [('qa',qa),('rehearsal',social),('interleaved',[b for pair in zip(qa,social) for b in pair])]:
        net.load_state_dict(state)
        opt=torch.optim.AdamW(net.parameters(),lr=.00004,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
        torch.manual_seed(37)
        stats=Counter(qa=6402 if tag!='rehearsal' else 0)
        for batch in study:
            x=tuple(t.to(a.DEVICE) for t in batch)
            stats.update(items=len(batch[0]),steps=1,wires_out=int(((batch[3][:,0]!=codec.ids[a.SENT])&(batch[3][:,0]!=codec.ids[a.TURN])).sum()))
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                loss=net.objective(x,codec.book)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            stats['total_loss']+=loss.item()
        print(tag,stats,flush=True)
        save(net,tag,cfg,stats['steps'],stats)
if __name__=='__main__':run()
