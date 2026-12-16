"""Continue the strongest social arm using the same topic switches at a lower learning rate."""
from study import topics,examples,domains,contextual,root,base
from collections import Counter
import sys,json,torch,random
sys.path.insert(0,str(root.parent/'e20_generalize'))
from prepare_mix import encode,a
from train import batches,source,save,Aligned,archive,point_cache
from adapt import blocks
def run():
    torch.set_num_threads(1)
    parent=base/'models/e23/pairs64-48/assistant.zip'
    cfg,state=archive.unpack(parent)
    # Restore E18 symbol order for the precomputed practice batches.
    stock,_=archive.unpack(source/'assistant.zip')
    cfg['vocab']={**stock['vocab'],**cfg['vocab']}
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    original=codec.prefer_copy
    keys=set(topics())
    codec.prefer_copy=lambda w:w in keys or original(w)
    rows=[encode(codec,ts) for d,k,uid,ts in contextual(list(examples(domains+('dialog',))))]
    assert len(rows)==1216 and all(rows)
    net=Aligned(cfg['width'],cfg['layers'],dropout=.03,pure=True).to(a.DEVICE)
    net.load_state_dict(state)
    opt=torch.optim.AdamW(net.parameters(),lr=.00004,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
    torch.manual_seed(37)
    practice=blocks(json.loads((root.parent/'e18_topics/brief.json').read_text()),False,random.Random(37),base/'e18/batches')
    for _ in range(1824):next(practice)
    stats=Counter()
    for epoch in range(1,9):
        for batch in batches(rows,random.Random(85+epoch),codec,Counter()):
            for kind,part in [('topic',batch),('practice',next(practice)),('practice',next(practice))]:
                x=tuple(t.to(a.DEVICE) for t in part)
                stats.update(steps=1,items=len(part[0]),wires_out=int(((part[3][:,0]!=codec.ids[a.SENT])&(part[3][:,0]!=codec.ids[a.TURN])).sum()))
                opt.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                    loss=net.objective(x,codec.book)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                stats[kind+'_loss']+=loss.item()
        print(epoch,stats['steps'],flush=True)
    tag='continue64-8'
    save(net,tag,cfg,stats['steps'],stats,experiment='e23',dest=root)
    dest=root/tag/'train.json'
    report=json.loads(dest.read_text())
    report.update(initial=point_cache.checksum(parent),parent='pairs64-48')
    dest.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':run()
