"""Supervised FunctionGemma adaptation on the literal multi-call SOP program, with full vocabulary loss."""
import time, math, sys, os
import torch
from circuits.lineage import attributes
import torch.nn.functional as F
from safetensors.torch import save_file
from transformers import AutoModelForCausalLM
from gemma_data import foundation, fingerprint, WORK, sha256, np, json, DIALOGUE

def foundation_model():
    path=foundation()
    assert sha256((path/'model.safetensors').read_bytes()).hexdigest()=='af4f8a7c4c5eb82291759fd828720c7bcfcb92a5274556d13dde3caccf5f427b'
    return AutoModelForCausalLM.from_pretrained(str(path),dtype=torch.bfloat16,
            attn_implementation='sdpa',local_files_only=True).cuda()


def batches(data,val,epoch):
    # Randomized length buckets, right padding. Causal attention never reads pads to the right.
    rng=np.random.default_rng(940+epoch)
    idx=data['indices'](val,epoch) if 'indices' in data else np.flatnonzero(data['dev']==val)
    lens=np.diff(data['offsets'])
    rng.shuffle(idx)
    idx=idx[np.argsort(lens[idx]//12,kind='stable')]
    result=[idx[i:i+64] for i in range(0,len(idx),64)]
    rng.shuffle(result)
    return result


def pack(data,ids):
    offsets,starts=data['offsets'],data['prefix'][ids]
    n=offsets[ids+1]-offsets[ids]
    pos=np.arange(((n.max()+7)//8)*8)
    idx=offsets[ids,None]+pos[None,:]
    x=data['tokens'][np.where(pos<n[:,None],idx,0)]
    sel=np.where((pos>=starts[:,None]) & (pos<n[:,None]))
    inputs=torch.as_tensor(x,dtype=torch.long,device='cuda')
    a,b=[torch.as_tensor(t,dtype=torch.long,device='cuda') for t in sel]
    return inputs,a,b


def objective(m,pack):
    x,a,b=pack
    with torch.autocast('cuda',dtype=torch.bfloat16):
        hidden=m.model(input_ids=x,use_cache=False,return_dict=True).last_hidden_state
        h=hidden[a,b-1]
        labels=x[a,b]
        # Project supervised positions only. All 262144 tokens participate.
        logits=m.lm_head(h)
        loss=F.cross_entropy(logits,labels)
    return loss,len(labels)


def update_parts(data,ids):
    """Split long presentations within the same 64-request optimizer update."""
    n=data['offsets'][ids+1]-data['offsets'][ids]
    target=n-data['prefix'][ids]
    if len(ids)>1 and (n.max()*len(ids)>17152 or target.sum()>2700):
        for part in np.array_split(ids,2):
            yield from update_parts(data,part)
    else:
        yield ids,int(target.sum())


def calculate(m,data,ids,train):
    # Each part contributes in proportion to its supervised token count. Keep every program,
    # the original update order, learning rate, clipping and number of optimizer steps.
    if not DIALOGUE:
        loss,n=objective(m,pack(data,ids))
        if train:loss.backward()
        return loss.detach(),n
    parts=list(update_parts(data,ids))
    count=sum(k for _,k in parts)
    result=0.
    for part,size in parts:
        loss,n=objective(m,pack(data,part))
        assert size==n
        weighted=loss*(n/count)
        if train:weighted.backward()
        result=result+weighted.detach()
    return result,count


def fit(epochs):
    from shared import require_fit_checks
    require_fit_checks()
    torch.manual_seed(731)
    from gemma_data import prepare
    data=prepare()
    if str(data.get('input_contract'))!='current-request-and-state':
        raise ValueError('Discard the legacy transcript cache and regenerate the model inputs')
    assert str(data['digest'])==fingerprint()
    train(epochs,data)

def train(epochs,data,*,folder=WORK,metadata=attributes):
    torch.manual_seed(731)
    m=foundation_model()
    embed=m.get_input_embeddings()
    assert embed.weight.data_ptr()==m.lm_head.weight.data_ptr()
    embed.weight.requires_grad_(False)
    for p in m.parameters():
        if p.requires_grad:
            p.data=p.data.float()
    params=[p for p in m.parameters() if p.requires_grad]
    print('total',m.num_parameters(),'trainable',sum(p.numel() for p in params),flush=True)
    optim=torch.optim.AdamW(params,lr=5e-5,betas=(.9,.95),weight_decay=.01,fused=True)
    total=len(batches(data,False,0))*epochs
    start=time.monotonic()
    at=0
    best=float('inf')
    report=[]
    print('updates',total,'start',time.ctime(),flush=True)
    for ep in range(epochs):
        m.train()
        whole=0.
        tokens=0
        t=time.monotonic()
        for ids in batches(data,False,ep):
            at+=1
            warm=min(200,total//10)
            scale=at/warm if at<warm else .15+.85*.5*(1+math.cos(math.pi*(at-warm)/(total-warm)))
            optim.param_groups[0]['lr']=scale*5e-5
            optim.zero_grad(set_to_none=True)
            loss,n=calculate(m,data,ids,True)
            norm=torch.nn.utils.clip_grad_norm_(params,1.)
            optim.step()
            whole+=loss.detach()*n
            tokens+=n
            if at in (1,5,20,50) or at%200==0:
                avg=float(whole/tokens)
                elapsed=time.monotonic()-start
                print('update',at,'loss',round(float(loss.detach()),4),'mean',round(avg,4),
                      'norm',round(float(norm),3),'elapsed',round(elapsed,1),
                      'est_min_left',round(elapsed*(total-at)/at/60,1),flush=True)
                if not math.isfinite(avg):
                    raise ValueError('non-finite objective')
        m.eval()
        with torch.no_grad():
            score,count=0.,0
            for ids in batches(data,True,0):
                v,n=calculate(m,data,ids,False)
                score+=v*n
                count+=n
        score=float(score/count)
        stat=dict(epoch=ep+1,train_nll=float(whole/tokens),dev_nll=score,updates=at,
                  elapsed=time.monotonic()-start,train_positions=tokens,dev_positions=count)
        print(stat,flush=True)
        report.append(stat)
        if score<best:
            best=score
            store={k:p.detach().bfloat16().cpu().contiguous() for k,p in m.named_parameters() if p.requires_grad}
            save_file(store,str(folder/'gemma-next.safetensors'),metadata=metadata('toolLLM',epochs,ep+1))
            os.replace(folder/'gemma-next.safetensors',folder/'gemma.safetensors')
        (folder/'gemma-fit.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    fit(int(sys.argv[1]))
