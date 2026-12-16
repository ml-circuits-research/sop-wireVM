"""Study explicit topic transfer while replaying the E18 conversation curriculum."""
from domain import domains,root,base,data,work
from collections import Counter
import random,sys,torch,json,time,hashlib
from wirevm import corpus,sop
sys.path.insert(0,str(root.parent/'e20_generalize'))
from prepare_mix import encode,size,positions,a,point_cache
from train import batches,source,save,Aligned,archive
from adapt import blocks

def build(codec,schema):
    work.mkdir(exist_ok=True)
    totals={}
    for name in domains():
        batch=[]
        stats=Counter()
        path=work/(name+'.vsa')
        words=data[name.split('-')[1]][0].split()
        with path.with_suffix('.tmp').open('wb') as f:
            for uid,split,ts in corpus.load(name):
                assert split=='train'
                topic=words[int(uid.split('-')[0])]
                old=codec.prefer_copy
                try:
                    codec.prefer_copy=lambda w:w==topic or old(w)
                    row=encode(codec,ts)
                finally:codec.prefer_copy=old
                assert row is not None and sum(map(positions,ts[:-1]))<88
                inputs=list(codec.rows(ts[:-1]))
                copied=[inputs[src][1][codec.symbols[label][1]] for i,actions,sources in row[1]
                        for label,src in zip(actions,sources) if src>=0]
                assert topic in copied,(name,uid,topic,copied)
                stats.update(items=1,wires=sum(map(size,ts)),targets=size(ts[-1]),copies=len(copied),
                             oov=int(topic not in codec.vocab))
                batch.append(row)
                if len(batch)==256:
                    f.write(point_cache.pack(batch))
                    batch=[]
            if batch:f.write(point_cache.pack(batch))
        path.with_suffix('.tmp').replace(path)
        print(name,stats,flush=True)
        totals[name]=dict(stats,sha256=point_cache.checksum(path),**point_cache.key(name,schema,codec.vocab))
    (root/'sources.json').write_text(json.dumps(totals,indent=2)+'\n')

def train(codec,cfg,state,names):
    manifest=json.loads((root/'sources.json').read_text())
    rows=[]
    for name in names:
        path=work/(name+'.vsa')
        meta=manifest[name]
        assert meta['sha256']==point_cache.checksum(path)
        assert all(meta[k]==v for k,v in point_cache.key(name,cfg['schema'],codec.vocab).items())
        with path.open('rb') as f:
            for part in point_cache.unpack(f):rows.extend(part)
    assert len(rows)==sum(manifest[k]['items'] for k in names)
    print('samples',len(rows),flush=True)
    net=Aligned(cfg['width'],cfg['layers'],dropout=.05,pure=True).to(a.DEVICE)
    net.load_state_dict(state)
    opt=torch.optim.AdamW(net.parameters(),lr=.000085,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
    torch.manual_seed(37)
    iterator=blocks(json.loads((root.parent/'e18_topics/brief.json').read_text()),False,random.Random(37),base/'e18/batches')
    stats=Counter()
    tag='scene' if names==domains() else 'subset-'+hashlib.sha256(','.join(names).encode()).hexdigest()[:8]
    for epoch in range(1,9):
        for batch in batches(rows,random.Random(37+epoch),codec,Counter()):
            for kind,part in [('scene',batch),('practice',next(iterator))]:
                x=tuple(t.to(a.DEVICE) for t in part)
                opt.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                    loss=net.objective(x,codec.book)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                stats.update(steps=1,items=len(part[0]))
                stats[kind+'_targets']+=int(((part[3][:,0]!=codec.ids[a.SENT])&(part[3][:,0]!=codec.ids[a.TURN])).sum())
                stats[kind+'_loss']+=loss.item()
        print(epoch,stats,flush=True)
        if epoch in (1,2,4,8):
            save(net,tag+str(epoch),cfg,stats['steps'],dict(stats,modules=names),experiment='e27',dest=root)

if __name__=='__main__':
    torch.set_num_threads(1)
    cfg,state=archive.unpack(source/'assistant.zip')
    schema=cfg['schema']
    codec=a.Codec(schema,cfg['vocab'],None,build_book='build' not in sys.argv)
    if 'build' in sys.argv:build(codec,schema)
    else:train(codec,cfg,state,sys.argv[1:] or domains())
