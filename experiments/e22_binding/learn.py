"""Paired restarts. Keep model, data, updates, rehearsal and sampling order fixed."""
import random,json,sys,torch
from collections import Counter
from encode_pairs import root,data,point_cache,a
from train import base,source,batches,save,archive,Aligned
from adapt import blocks

def samples(tag):
    manifest=json.loads((root/'pairs.json').read_text())
    rows=[]
    for i,hashes in enumerate(manifest['chunks']):
        path=data/f'{tag}-{i}.vsa'
        assert point_cache.checksum(path)==hashes[tag]
        with path.open('rb') as f:
            for group in point_cache.unpack(f):rows.extend(group)
    assert len(rows)==manifest['stats']['items']
    return rows

def study(tag,codec,net,state,cfg,passes):
    rows=samples(tag)
    net.load_state_dict(state)
    opt=torch.optim.AdamW(net.parameters(),lr=.00004,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
    torch.manual_seed(37)
    iterator=blocks(json.loads((root.parent/'e18_topics/brief.json').read_text()),False,random.Random(37),base.parent/'e18/batches')
    stats=Counter()
    for epoch in range(1,passes+1):
        for batch in batches(rows,random.Random(37+epoch),codec,Counter()):
            for kind,part in [('topic',batch),('practice',next(iterator))]:
                x=tuple(t.to(a.DEVICE) for t in part)
                stats.update(steps=1,items=len(part[0]),wires_out=int(((part[3][:,0]!=codec.ids[a.SENT])&(part[3][:,0]!=codec.ids[a.TURN])).sum()))
                stats[kind+'_copies']+=int((part[4]>=0).sum())
                opt.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                    loss=net.objective(x,codec.book)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                stats[kind+'_loss']+=loss.item()
            if stats['steps']%400==0:print(tag,epoch,stats['steps'],round(stats['topic_loss']*2/stats['steps'],4),flush=True)
        if epoch in (1,passes):
            save(net,tag+str(epoch),cfg,stats['steps'],stats,experiment='e22',dest=root)
    return stats

def run(tags,passes):
    torch.set_num_threads(1)
    cfg,state=archive.unpack(source/'assistant.zip')
    assert cfg['pure']
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    net=Aligned(cfg['width'],cfg['layers'],dropout=.1,pure=True).to(a.DEVICE)
    totals=[study(tag,codec,net,state,cfg,passes) for tag in tags]
    for k in ['items','steps','wires_out','practice_copies']:
        assert len({t[k] for t in totals})==1
if __name__=='__main__':run(['ordinary','binding'],3)
