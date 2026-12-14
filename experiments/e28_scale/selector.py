"""Stream all 145 SODA train shards through E17's objective, with bounded temporary storage."""
import sys,json,time,tempfile,shutil,random,copy
from pathlib import Path
import numpy as np
import torch
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e17_review'))
import selector as model
import rank_data as rank
from wirevm import point_cache
folder=rank.base.parent/'e28/search'
device=model.device

def tensors(path):
    with np.load(path) as f:
        meta=json.loads(str(f['meta']))
        n=meta['users']
        generated=np.zeros((n,2432),dtype='e')
        flags=np.zeros((n,3),dtype='i')
        mask=np.zeros(n,dtype=bool)
        at=f['generated_for']
        generated[at]=f['generated']
        flags[at]=f['generated_flags']
        mask[at]=True
        arrays=[f['groups'],f['q'],f['r'],f['flags'],f['gap'],generated,flags,mask]
        return meta,[torch.from_numpy(a).to(device) for a in arrays]

def main():
    assert device=='cuda'
    torch.set_num_threads(1)
    torch.manual_seed(519)
    folder.mkdir(exist_ok=True,parents=True)
    model.folder=model.root=folder
    net=model.Selector().to(device)
    opt=torch.optim.AdamW(net.parameters(),lr=.002,weight_decay=.02,fused=True)
    codec,teacher,_=rank.a.load(rank.model)
    types=sorted(codec.enc.contract.slots)
    deny=rank.blocked()
    existing=json.loads((root.parent/'e17_review/selector.json').read_text())['sources']
    order=list(range(145))
    random.Random(519).shuffle(order)
    report=dict(seed=519,order=order,sources=[],parameters=sum(p.numel() for p in net.parameters()))
    resume=folder/'resume.pt'
    if resume.exists():
        saved=torch.load(resume,map_location='cpu',weights_only=True)
        net.load_state_dict(saved['net'])
        opt.load_state_dict(saved['opt'])
        torch.cuda.set_rng_state(saved['gpu'])
        report=saved['report']
        assert report['order']==order
    for j,i in enumerate(order):
        if j<len(report['sources']):continue
        assert shutil.disk_usage(folder).free>6*1024**3
        start=time.monotonic()
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            rank.folder=rank.base/'rank' if i<32 else Path(tmp)
            path=rank.folder/f'rows-{i}.npz'
            if i>=32:rank.build(i,codec,teacher,types,deny)
            meta,data=tensors(path)
            if i<32:assert meta==existing[i]
            assert meta['types']==types and meta['name']==f'scale-soda-{i:04d}'
            meta['digest']=point_cache.checksum(path)
        n=meta['users']
        rate=.002*(.15+.85*np.cos(j*np.pi/(2*len(order)))**2)
        opt.param_groups[0]['lr']=float(rate)
        total=0.
        for ids in torch.randperm(n,device=device).split(512):
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16):
                loss=model.objective(net,data,ids)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),2.,error_if_nonfinite=True)
            opt.step()
            total+=loss.item()*len(ids)
        meta.update(seconds=round(time.monotonic()-start,2),loss=total/n)
        report['sources'].append(meta)
        for k in ['users','dialogs','generated']:report[k]=sum(s[k] for s in report['sources'])
        torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),report=report,gpu=torch.cuda.get_rng_state()),resume.with_suffix('.tmp'))
        resume.with_suffix('.tmp').replace(resume)
        model.write(folder/'progress.json',report)
        print(j+1,i,report['users'],meta['seconds'],meta['loss'],flush=True)
    model.export(copy.deepcopy(net),data,report)
if __name__=='__main__':main()
