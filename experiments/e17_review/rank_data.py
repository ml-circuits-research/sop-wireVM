"""Use only SODA train conversations and frozen wireVSS outputs for the learned selector."""
from collections import deque
from pathlib import Path
from hashlib import sha256
import json,re,sys,time
import numpy as np
import torch
from wirevm import assistant as a,corpus
from wirevm.sop import parse
from wirevm.stream import convert
from negative import folder,blocked,norm
from bpe_data import base,root,prev,write
sys.path.insert(0,str(prev))
from vectors import summarize
model=base.parent/'models/e16/wave-10/focused'
def sentence_keys(t):
    return {tuple(v) for line in t['texts'] if len(v:=re.findall(r'[^\W_]+',line.lower()))>=3}

def data(source,codec,deny,produced,types):
    for uid,split,raw in corpus.load(source):
        if split!='train' or len(raw)<4 or not all(all(t['circuits']) for t in raw):continue
        turns=convert(raw)
        if any(t['role']!=('user' if i%2==0 else 'assistant') for i,t in enumerate(turns)):continue
        # No extra transcript besides what the browser would retain at the answer boundary.
        pairs=[]
        for user,answer in zip(turns[::2],turns[1::2]):
            u,x=[np.stack([v for v,_,_ in codec.rows([t])]) for t in (user,answer)]
            kind=types.index(parse(answer['circuits'][0])[0].type)
            pairs.append((user,answer,u,x,kind,summarize(u[1:-1]),summarize(x[1:-1])))
        prior=deque()
        for i,(user,answer,u,x,kind,q,r) in enumerate(pairs):
            n=len(u)+1
            while prior and sum(len(a)+len(b) for a,b,_,_,_ in prior)+n>88:prior.popleft()
            if n<=88 and norm(user['text']) not in deny:
                past=np.zeros(768,dtype='f')
                for _,_,p,b,_ in prior:
                    past=.3*past+.4*np.concatenate((p[2048:],b[2048:]))
                old=prior[-1][-1] if prior else set()
                other=next((k for j in range(1,len(pairs)) if norm(pairs[k:=(i+j)%len(pairs)][1]['text'])!=norm(answer['text'])),None)
                if other is not None:
                    context=np.concatenate([v for a1,a2,*_ in prior for v in (a1,a2)]+[u,x[:1]])
                    assert len(context)<=88 and np.array_equal(context[-1],codec.control('role:assistant'))
                    wrong=pairs[other]
                    alt=(wrong[6],wrong[4],int(bool(old&sentence_keys(wrong[1]))),1)
                    positive=(r,kind,int(bool(old&sentence_keys(answer))),1)
                    generated=None
                    if i==0 and uid in produced:
                        g=produced[uid]
                        if not g.get('error') and norm(g['text'])!=norm(answer['text']):
                            p=np.stack([v for v,_,_ in codec.rows([g])])
                            generated=(summarize(p[1:-1]),types.index(parse(g['circuits'][0])[0].type),0,int(g['status']=='complete'))
                    yield uid,context,np.concatenate((q,past)),positive,alt,generated
            prior.append((u,x,q,r,sentence_keys(answer)))

@torch.inference_mode()
def scores(net,codec,contexts,types):
    n=len(contexts)
    length=max(map(len,contexts))
    x=np.zeros((n,length,2432),dtype='f')
    for i,c in enumerate(contexts):x[i,:len(c)]=c
    idx=torch.tensor([len(c)-1 for c in contexts],device=a.DEVICE)
    h=net.encode(torch.as_tensor(x,device=a.DEVICE))[torch.arange(n,device=a.DEVICE),idx]
    initial=net.state(h)[None]
    o,_=net.fields(codec.book[0].view(1,1,-1).expand(n,1,-1).contiguous(),initial)
    logits=net.scores(o[:,0],codec.book[[codec.ids['type',k] for k in types]])
    # Difference of chosen type and its strongest legal competitor, also for non-greedy candidates.
    top,which=logits.topk(2,dim=1)
    gap=logits-top[:,:1]
    gap.scatter_(1,which[:,:1],top[:,:1]-top[:,1:])
    return gap.cpu().numpy()

def build(i,codec,net,types,deny):
    name=f'scale-soda-{i:04d}'
    dest=folder/f'rows-{i}.npz'
    if dest.exists():
        with np.load(dest) as f:return json.loads(str(f['meta']))
    generated={}
    if i<8:
        path=folder/f'generated-{i}.json'
        while not path.exists():time.sleep(3)
        generated=json.loads(path.read_text())
    groups=[]
    ids={}
    prompts=[]
    cand=[]
    signals=[]
    gen=[]
    gaps=[]
    contexts=[]
    for uid,x,q,positive,alt,g in data(name,codec,deny,generated,types):
        groups.append(ids.setdefault(uid,len(ids)))
        prompts.append(q.astype('e'))
        cand.append(np.stack([positive[0],alt[0]]).astype('e'))
        signals.append([positive[1:],alt[1:]])
        if g is not None:gen.append((len(groups)-1,g))
        contexts.append(x)
        if len(contexts)==128:
            gaps.extend(scores(net,codec,contexts,types))
            contexts.clear()
    if contexts:gaps.extend(scores(net,codec,contexts,types))
    meta=dict(name=name,users=len(groups),dialogs=len(ids),generated=len(gen),types=types)
    with dest.with_suffix('.tmp').open('wb') as f:
        np.savez(f,meta=json.dumps(meta),groups=np.array(groups,dtype='i'),q=np.stack(prompts),r=np.stack(cand),
                 flags=np.array(signals,dtype='i'),gap=np.stack(gaps).astype('e'),
                 generated_for=np.array([i for i,_ in gen],dtype='i'),
                 generated=np.array([g[0] for _,g in gen],dtype='e').reshape(-1,2432),
                 generated_flags=np.array([g[1:] for _,g in gen],dtype='i').reshape(-1,3))
    dest.with_suffix('.tmp').replace(dest)
    return meta

if __name__=='__main__':
    index=int(sys.argv[1])
    torch.set_num_threads(1)
    codec,net,_=a.load(model)
    types=sorted(codec.enc.contract.slots)
    deny=blocked()
    for i in range(index,32,4):
        start=time.monotonic()
        meta=build(i,codec,net,types,deny)
        print(i,meta['users'],meta['generated'],round(time.monotonic()-start,1),flush=True)
