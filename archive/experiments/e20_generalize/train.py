"""Compare equal-size final practices with and without instruction and everyday data."""
from collections import Counter
import json,random,sys,time,shutil,subprocess,torch
from prepare_mix import cache,base,knowledge,root,point_cache,a,reading
from wirevm import archive,distribution
sys.path.insert(0,str(root.parent/'e13_dialogue'))
from alignment import Aligned,targets
models=base.parent/'models'
source=models/'e18/wave-22/brief'
start=time.monotonic()

def shard(i):return f'scale-soda-{i:04d}'
def samples(names,codec):
    for name in names:
        meta=cache/(name+'.json')
        while not meta.exists():
            if time.monotonic()-start>900:raise TimeoutError(name)
            time.sleep(3)
        info=json.loads(meta.read_text())
        path=cache/(name+'.vsa')
        assert all(info[k]==v for k,v in point_cache.key(name,reading.declared_schema(),codec.vocab).items())
        assert point_cache.checksum(path)==info['sha256']
        count=0
        with path.open('rb') as f:
            for group in point_cache.unpack(f):
                for row in group:
                    count+=1
                    yield row
        assert count==info['counts']['items']

def batches(rows,rng,codec,stats):
    rng.shuffle(rows)
    rows.sort(key=lambda r:len(r[0]))
    order=list(range(0,len(rows),32))
    rng.shuffle(order)
    for i in order:
        part=rows[i:i+32]
        batch=a.pack_batch(part,device='cpu')
        stats['steps']+=1
        stats['items']+=len(part)
        stats['wires_out']+=int(((batch[3][:,0]!=codec.ids[a.SENT])&(batch[3][:,0]!=codec.ids[a.TURN])).sum())
        stats['positions']+=sum(len(x) for x,y in part)
        yield (*batch,*targets(batch,codec))

def train(net,codec,opt,rows,rng,stats):
    net.train()
    for batch in batches(rows,rng,codec,stats):
        x=tuple(t.to(a.DEVICE) for t in batch)
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
            loss=net.objective(x,codec.book)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        stats['total_loss']+=loss.item()
    print(stats['steps'],stats['items'],stats['wires_out'],round(stats['total_loss']/stats['steps'],4),round(time.monotonic()-start,1),flush=True)

def save(net,tag,cfg,steps,stats,*,experiment='e20',dest=root):
    folder=models/experiment/tag
    folder.mkdir(parents=True,exist_ok=True)
    archive.pack(folder/'assistant.zip',net,int8=True,**dict(cfg,steps=cfg['steps']+steps))
    shutil.copy(source/'decodeNL.zip',folder/'decodeNL.zip')
    distribution.build(folder,folder/'chat.zip')
    result=json.loads(subprocess.check_output([sys.executable,'browser/export.py',folder/'chat.zip',folder/'browser.zip']))
    report=dict(initial=point_cache.checksum(source/'assistant.zip'),seed=37,stage=tag,stage_volume=dict(stats),
                new_steps=steps,portable=result,elapsed=round(time.monotonic()-start,2))
    out=dest/tag
    out.mkdir(exist_ok=True)
    (out/'train.json').write_text(json.dumps(report,indent=2)+'\n')
    print('saved',tag,flush=True)

def run():
    torch.set_num_threads(1)
    cfg,state=archive.unpack(source/'assistant.zip')
    assert cfg['pure']
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    net=Aligned(cfg['width'],cfg['layers'],dropout=.1,pure=True).to(a.DEVICE)
    net.load_state_dict(state)
    def optimizer():
        return torch.optim.AdamW(net.parameters(),lr=.00004,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
    opt=optimizer()
    torch.manual_seed(37)
    rng=random.Random(37)
    stats=Counter()
    for i in range(144,20,-4):
        rows=list(samples([shard(j) for j in range(i,i-4,-1)],codec))
        train(net,codec,opt,rows,rng,stats)
        if i in (144,116,24):save(net,'soda-'+str(148-i),cfg,stats['steps'],stats)
    # The two arms restart from identical unquantized weights and equal update budgets.
    state={k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
    final=list(samples([shard(i) for i in range(21)],codec))
    extra=list(samples(knowledge,codec))
    random.Random(37).shuffle(final)
    assert len(final)>len(extra)>0
    for tag in ('dialogue','instruction'):
        rows=final.copy()
        if tag=='instruction':rows[:len(extra)]=extra
        net.load_state_dict(state)
        torch.manual_seed(37)
        counts=Counter(qa=len(extra) if tag=='instruction' else 0)
        train(net,codec,optimizer(),rows,random.Random(37),counts)
        save(net,tag,cfg,stats['steps']+counts['steps'],counts)
if __name__=='__main__':run()
