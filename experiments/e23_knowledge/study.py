"""Adapt wireVSS to nested pools of topics, changing training data only."""
from extract import base,work,root
import sys,random,json,re,csv,gzip,hashlib
from collections import Counter
from wirevm import corpus,sop
domains=('objects','wiki','humor')
def sources(d):
    name='knowledge-'+d+'-v1'
    with (corpus.folder(name)/'manifest.csv').open() as f:meta=next(csv.DictReader(f))
    blob=gzip.decompress((corpus.compressed_folder(name)/'sources.csv.gz').read_bytes())
    assert hashlib.sha256(blob).hexdigest()==meta['sources_sha256']
    return {r['id']:r for r in csv.DictReader(blob.decode().splitlines())}
def topics():
    jokes=sorted(sources('humor'))
    others=sorted(set(sources('wiki'))-set(jokes))
    rng=random.Random(371)
    rng.shuffle(jokes)
    rng.shuffle(others)
    return [s for j,k in enumerate(jokes) for s in [k,*others[3*j:3*j+3]]]
def examples(groups=domains):
    for d in groups:
        attrs=sources(d)
        for uid,split,ts in corpus.load('knowledge-'+d+'-v1'):
            assert split=='train'
            yield d,attrs[uid.split('-')[0]]['subject'],uid,ts
def contextual(pool):
    # Only prefix first-half training items. Final supervision remains unchanged.
    keys=topics()[:32]
    rng=random.Random(775)
    starts=[(k,ts) for d,k,uid,ts in pool if k in keys and len(ts)==2 and d=='objects']
    for d,k,uid,ts in pool:
        if k in keys and len(ts)==2 and int(uid.split('-')[1])%2==0:
            prior=rng.choice([turns for other,turns in starts if other!=k])
            ts=[*prior,*ts]
        yield d,k,uid,ts

def train(tags):
    sys.path.insert(0,str(root.parent/'e20_generalize'))
    from prepare_mix import encode,size,a
    from train import batches,source,save,Aligned,archive
    from adapt import blocks
    import torch
    torch.set_num_threads(1)
    cfg,state=archive.unpack(source/'assistant.zip')
    assert cfg['pure']
    pool=list(examples(domains+('dialog',) if any(t.startswith(('pairs','switch')) for t in tags) else domains))
    if any(t.startswith('switch') for t in tags):
        assert tags==['switch64']
        pool=list(contextual(pool))
    words={v for _,_,_,ts in pool for c in ts[-1]['circuits'] for w in sop.parse(c) for _,v in w.strings()}
    extra=sorted(words-set(cfg['vocab']))
    cfg['vocab'].update(dict.fromkeys(extra,1))
    codec=a.Codec(cfg['schema'],cfg['vocab'],None)
    stock=codec.prefer_copy
    allowed=set(topics())
    codec.prefer_copy=lambda w:w in allowed or stock(w)
    print('additional literal points',len(extra),flush=True)
    data=[(d,k,encode(codec,ts),size(ts[-1]),sum(map(size,ts))) for d,k,uid,ts in pool]
    assert all(p for _,_,p,_,_ in data)
    net=Aligned(cfg['width'],cfg['layers'],dropout=.1,pure=True).to(a.DEVICE)
    for tag in tags:
        net.load_state_dict(state)
        extended=tag.startswith(('deep','fast','pairs'))
        fast=tag.startswith(('fast','pairs','switch'))
        net.drop.p=.03 if fast else .1
        opt=torch.optim.AdamW(net.parameters(),lr=.00018 if fast else .00004,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda')
        torch.manual_seed(37)
        practice=blocks(json.loads((root.parent/'e18_topics/brief.json').read_text()),False,random.Random(37),base/'e18/batches')
        stats=Counter(extra_points=len(extra))
        if tag=='zero':
            save(net,tag,cfg,0,stats,experiment='e23',dest=root)
            continue
        n=int(re.search('[0-9]+',tag)[0])
        selected=set(topics()[:n])
        groups={'switch':domains+('dialog',),'deep':domains,'fast':domains,'pairs':domains+('dialog',),'mix':domains,'facts':domains[:2],'objects':domains[:1],'wiki':domains[1:2]}[tag.rstrip('0123456789')]
        rows=[]
        for d,k,p,h,g in data:
            if k in selected and d in groups:
                stats.update(distinct_items=1,distinct_target_wires=h,distinct_wires=g)
                rows.append(p)
        checkpoints=(24,48) if tag=='switch64' else (24,48,96) if extended else (8,24)
        for epoch in range(1,1+max(checkpoints)):
            for batch in batches(rows,random.Random(37+epoch),codec,Counter()):
                for kind,part in [('topic',batch),('practice',next(practice))]:
                    x=tuple(t.to(a.DEVICE) for t in part)
                    stats.update(steps=1,items=len(part[0]),wires_out=int(((part[3][:,0]!=codec.ids[a.SENT])&(part[3][:,0]!=codec.ids[a.TURN])).sum()))
                    opt.zero_grad(set_to_none=True)
                    with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                        loss=net.objective(x,codec.book)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                    opt.step()
                    stats[kind+'_loss']+=loss.item()
            if epoch in checkpoints:
                print(tag,epoch,stats['steps'],stats['topic_loss']*2/stats['steps'],flush=True)
                save(net,tag+'-'+str(epoch),cfg,stats['steps'],stats,experiment='e23',dest=root)
if __name__=='__main__':train(sys.argv[1:] or ['zero','mix16','mix32','mix64','objects64','wiki64','facts64'])
