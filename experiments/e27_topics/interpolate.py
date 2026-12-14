"""Test reduced movement away from E18 without any inference changes."""
import torch
from learn import source,archive,a,Aligned,save,root,base,point_cache

def run():
    torch.set_num_threads(1)
    cfg,start=archive.unpack(source/'assistant.zip')
    path=base/'models/e27/scene1/assistant.zip'
    final,end=archive.unpack(path)
    assert final['vocab']==cfg['vocab'] and final['schema']==cfg['schema']
    assert final['steps']==cfg['steps']+874
    net=Aligned(cfg['width'],cfg['layers'],dropout=.05,pure=True)
    for tag,alpha in [('half',.5),('threequarters',.75)]:
        net.load_state_dict({k:torch.lerp(start[k].float(),end[k].float(),alpha) for k in start})
        meta=dict(scene1=point_cache.checksum(path),fraction=alpha)
        save(net,tag,cfg,874,meta,experiment='e27',dest=root)
if __name__=='__main__':run()
