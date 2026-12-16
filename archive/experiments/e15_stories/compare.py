"""Same TinyStories stories, causal blocks, batches, optimizer and update count, two output representations."""
import argparse, csv, json, random, sys, time
from collections import Counter
from hashlib import sha256
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from tokenizers import Tokenizer,models,pre_tokenizers,trainers,decoders
from wirevm import corpus,reading,assistant as a,archive
from wirevm.sop import parse
from wirevm.wirelm import WireLM
from wirevm.stream import convert
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/'e11_scale'))
from curve import predict

def data(name):
    for uid,split,ts in corpus.load(name):
        if all(ts[0]['circuits']):
            yield uid,split,convert(ts)[0]

def build(train):
    vocab=Counter(s for _,t in train for c in t['circuits'] for w in parse(c) for _,s in w.strings())
    tok=Tokenizer(models.BPE())
    tok.pre_tokenizer=pre_tokenizers.ByteLevel(add_prefix_space=True)
    tok.decoder=decoders.ByteLevel()
    trainer=trainers.BpeTrainer(vocab_size=5220,initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
                                special_tokens=['<start>','<end>'],show_progress=False)
    tok.train_from_iterator((t['text'] for _,t in train),trainer)
    return a.Codec(reading.declared_schema(),dict(sorted(vocab.items())),None),tok

def pack_text(rows):
    n=max(len(s) for s,k in rows)
    x=torch.zeros((len(rows),n-1),dtype=torch.long)
    y=torch.full_like(x,-1)
    for j,(s,k) in enumerate(rows):
        x[j,:len(s)-1]=torch.tensor(s[:-1])
        y[j,k-1:len(s)-1]=torch.tensor(s[k:])
    return x,y

def windows(seq):
    start=0
    while start<len(seq)-1:
        end=min(start+(512 if not start else 256),len(seq)-1)
        base=max(0,end-512)
        yield seq[base:end+1],start-base+1
        start=end

def pairs(dev,codec,tok):
    # Compare joint assignments, cancelling standalone frequency of each candidate continuation.
    pool=[(uid,t) for uid,t in dev if len(t['circuits'])>=4 and sum(c.count('\n')+1 for c in t['circuits'][:4])<72]
    random.Random(103).shuffle(pool)
    pool=pool[:2*(len(pool)//2)]
    rows=[]
    for i in range(0,len(pool),2):
        for u,context in pool[i:i+2]:
            for v,answer in pool[i:i+2]:
                before=context['circuits'][:3]
                candidate=answer['circuits'][3]
                start=1+sum(c.count('\n')+2 for c in before)
                item=dict(role='assistant',circuits=before+[candidate])
                (x,labels),=codec.chunks([item],score_from=start)
                # Exclude end of turn since this is an interior sentence.
                assert labels[-1][1]==[codec.ids[a.TURN]]
                assert labels[0][0]==start-1
                prefix=tok.encode(' '.join(context['texts'][:3])).ids
                seq=tok.encode(' '.join(context['texts'][:3]+[answer['texts'][3]])).ids
                assert seq[:len(prefix)]==prefix and len(seq)<=512
                rows.append((u+'-'+v,x,labels[:-1],([0]+seq,len(prefix)+1)))
    return rows

def metric(nll):
    sums=np.array([s for s,c in nll]).reshape(-1,4)
    correct=sums[:,0]+sums[:,3]
    swap=sums[:,1]+sums[:,2]
    return dict(nll=round(sum(s for s,c in nll[::4]+nll[3::4])/sum(c for s,c in nll[::4]+nll[3::4]),5),
                preferred=int((correct<swap).sum()),ties=int((correct==swap).sum()),pairs=len(sums))

@torch.inference_mode()
def validate(wire,text,codec,tests):
    wire.eval();text.eval()
    ws=predict(wire,codec,[row[:3] for row in tests])
    tw=[(float(ws[k][0]),int(ws[k][1])) for k,_,_,_ in tests]
    tt=[]
    for i in range(0,len(tests),24):
        x,y=(m.to(a.DEVICE) for m in pack_text([row[3] for row in tests[i:i+24]]))
        values=F.cross_entropy(text(x).transpose(1,2),y,ignore_index=-1,reduction='none')
        tt.extend(zip(values.sum(1).tolist(),(y>=0).sum(1).tolist()))
    return dict(wire=metric(tw),bpe=metric(tt)),[[k,*w,*t] for (k,*_),w,t in zip(tests,tw,tt)]


def prepare(rows,codec,tok):
    items=[]
    count=Counter(stories=len(rows))
    for uid,t in rows:
        encoded=[0]+tok.encode(t['text']).ids+[1]
        chunks=list(codec.chunks([t]))
        items.append((uid,len(encoded),chunks,list(windows(encoded))))
        count['circuits']+=len(t['circuits'])
        count['words']+=len(t['text'].split())
        count['wires']+=sum(c.count('\n')+1 for c in t['circuits'])
        count['bpe_tokens']+=len(encoded)-2
        for _,labels in chunks:
            count['wire_actions']+=sum(len(ids) for _,ids,_ in labels)
            count['unknown_actions']+=sum(ids.count(codec.ids[a.UNKNOWN]) for _,ids,_ in labels)
    return items,dict(count,digest=sha256(''.join(x[0] for x in items).encode()).hexdigest())


def main(models,epochs,extra):
    torch.manual_seed(37)
    rng=random.Random(37)
    source=list(data('stories-spacy-v1'))
    train=[(uid,t) for uid,split,t in source if split=='train']
    dev=[(uid,t) for uid,split,t in source if split=='test']
    codec,tok=build(train)
    tests=pairs(dev,codec,tok)
    wire=a.Assistant(384,6,pure=True).to(a.DEVICE)
    text=WireLM(tok.get_vocab_size(),6,384,6,512).to(a.DEVICE)
    folder=models/'e15'
    folder.mkdir(exist_ok=True,parents=True)
    tok.save(str(folder/'tokenizer.json'))
    opt=[torch.optim.AdamW(net.parameters(),lr=.0005,betas=(.9,.98),weight_decay=.04,fused=a.DEVICE=='cuda') for net in (wire,text)]
    log=dict(params=[sum(p.numel() for p in n.parameters()) for n in (wire,text)],vocab=[len(codec.vocab),tok.get_vocab_size()],seed=37,lr=.0005,batch=20,stages=[],sources={})
    print(log,flush=True)
    step=0
    seen={uid for uid,_,_ in source}
    def save(tag):
        results,rows=validate(wire,text,codec,tests)
        with (root/(tag+'.csv')).open('w') as f:
            wr=csv.writer(f,lineterminator='\n')
            wr.writerow(['pair','wire_nll_sum','actions','bpe_nll_sum','tokens'])
            wr.writerows(rows)
        log['stages'].append(dict(tag=tag,step=step,**results))
        (root/'results.json').write_text(json.dumps(log,indent=2)+'\n')
        print(log['stages'][-1],flush=True)
        if step:
            archive.pack(folder/tag/'assistant.zip',wire,int8=True,architecture='assistant-v1',pure=True,
                         schema=reading.declared_schema(),vocab=codec.vocab,epoch=len(log['stages'])-1,steps=step,width=384,layers=6)
            archive.pack(folder/tag/'token.zip',text,int8=True,architecture='bpe',vocab=tok.get_vocab_size(),layers=6,width=384,heads=6,length=512)
    save('init')
    for j in range(extra+1):
        name='stories-spacy-v1' if not j else f'scale-stories-{j-1:04}'
        if j:
            deadline=time.monotonic()+1500
            while not (corpus.folder(name)/'manifest.csv').exists():
                if time.monotonic()>deadline:raise TimeoutError(name)
                time.sleep(5)
            train=[]
            for uid,split,t in data(name):
                if uid in seen:continue
                seen.add(uid)
                if split=='train':train.append((uid,t))
        samples,stats=prepare(train,codec,tok)
        log['sources'][name]=stats
        print(name,stats,flush=True)
        for epoch in range(epochs if not j else 1):
            wire.train();text.train()
            rng.shuffle(samples)
            samples.sort(key=lambda s:s[1])
            order=list(range(0,len(samples),20))
            rng.shuffle(order)
            for i in order:
                group=samples[i:i+20]
                for idx,net in enumerate([wire,text]):
                    opt[idx].zero_grad(set_to_none=True)
                    with torch.autocast('cuda',dtype=torch.bfloat16,enabled=a.DEVICE=='cuda'):
                        if idx==0:
                            batch=a.pack_batch([s for row in group for s in row[2]])
                            loss=wire.objective(batch,codec.book)
                        else:
                            x,y=(v.to(a.DEVICE) for v in pack_text([s for row in group for s in row[3]]))
                            loss=F.cross_entropy(text(x).transpose(1,2),y,ignore_index=-1)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                    opt[idx].step()
                step+=1
            save('pass-'+str(epoch+1) if not j else 'more-'+str(j))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('--epochs',default=4,type=int)
    ap.add_argument('--extra',default=2,type=int)
    opts=ap.parse_args()
    main(opts.models,opts.epochs,opts.extra)
