"""Measure the stability/transfer trade-off with one compiled model per interpolation."""
import torch
from learn import source,archive,a,Aligned,save,root,base,point_cache

def run():
    torch.set_num_threads(1)
    cfg,start=archive.unpack(source/'assistant.zip')
    path=base.parent/'models/e22/binding3/assistant.zip'
    final,end=archive.unpack(path)
    assert final['vocab']==cfg['vocab'] and final['schema']==cfg['schema']
    assert final['steps']==cfg['steps']+2430
    net=Aligned(cfg['width'],cfg['layers'],dropout=.1,pure=True)
    for tag,alpha in [('half',.5),('threequarters',.75)]:
        state={k:torch.lerp(start[k].float(),end[k].float(),alpha) for k in start}
        net.load_state_dict(state)
        meta=dict(binding3=point_cache.checksum(path),fraction=alpha)
        save(net,tag,cfg,2430,meta,experiment='e22',dest=root)
if __name__=='__main__':run()
