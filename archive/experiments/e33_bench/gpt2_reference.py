"""Frozen GPT-2 small on exactly the local question wording. Separate from VSA training and chat."""
import json,torch,os
from fetch import work,sources
from public_data import raw
from tokenizers import Tokenizer
from transformers import GPT2LMHeadModel
from torch.nn import functional as F

def batches(items,limit=2048):
    batch=[]
    for item in sorted(items,key=lambda x:len(x[2])):
        if batch and (len(batch)+1)*len(item[2])>limit:
            yield batch
            batch=[]
        batch.append(item)
    if batch:yield batch

@torch.inference_mode()
def run():
    assert torch.cuda.is_available()
    torch.set_num_threads(1)
    folder=work/'gpt2'
    tok=Tokenizer.from_file(str(folder/'tokenizer.json'))
    net=GPT2LMHeadModel.from_pretrained(folder,local_files_only=True).eval().cuda().bfloat16()
    assert sum(v.numel() for v in net.parameters())==124439808
    for label in [*sources,'LAMBADA-plain']:
        if label=='BrainTeaser-SP':continue
        name=label.split('-plain')[0]
        out=work/(label+'-gpt2.json')
        if out.exists():continue
        scores=[]
        items=[]
        for i,q,choices,gold in raw(name):
            labels=choices or [gold]
            ctx=tok.encode(q).ids
            if label=="LAMBADA":ctx+=tok.encode(' What is the next word?').ids
            targets=[tok.encode(' '+x).ids for x in labels]
            assert all(targets)
            ctx=ctx[-(1024-max(map(len,targets))):]
            for k,t in enumerate(targets):items.append((i,k,ctx+t,len(t)))
            scores.append([gold,[None]*len(targets)])
        for batch in batches(items):
            width=max(len(x) for _,_,x,_ in batch)
            x=torch.tensor([x+[0]*(width-len(x)) for _,_,x,_ in batch],device='cuda')
            h=net.transformer(input_ids=x,use_cache=False).last_hidden_state
            ids=[(j,k) for j,(_,_,seq,n) in enumerate(batch) for k in range(len(seq)-n,len(seq))]
            b,c=torch.tensor(ids,device='cuda').T
            logits=net.lm_head(h[b,c-1]).float()
            y=x[b,c]
            if name=='LAMBADA':vals=(logits.argmax(1)==y).float()
            else:vals=F.cross_entropy(logits,y,reduction='none')
            costs=torch.zeros(len(batch),device='cuda').scatter_add_(0,b,vals).cpu().tolist()
            for (i,k,_,n),cost in zip(batch,costs,strict=True):scores[i][1][k]=cost/n
        assert all(v is not None for _,s in scores for v in s)
        out.with_suffix('.tmp').write_text(json.dumps(scores))
        out.with_suffix('.tmp').replace(out)
        print(label,len(scores),flush=True)
if __name__=='__main__':run()
