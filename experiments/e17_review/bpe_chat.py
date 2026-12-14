"""One greedy continuation with free history, using the portable quantized model."""
import json,re,sys,time
from tokenizers import Tokenizer
from bpe import out,params,device,root,write
from panels import inputs,panels
from wirevm import archive,textdata
from wirevm.wirelm import WireLM
import torch
def signature(t):return re.findall(r'[^\W_]+',t.lower())
def loop(text):
    words=signature(text)
    for n in range(2,len(words)//3+1):
        for j in range(len(words)-3*n+1):
            if words[j:j+n]==words[j+n:j+2*n]==words[j+2*n:j+3*n]:return True
    return False
@torch.inference_mode()
def generate(net,tok,history,user):
    prefix=[0]+tok.encode(user).ids+[2,1]
    kept=0
    for old in reversed(history):
        if len(old)+len(prefix)>384:break
        prefix=old+prefix
        kept+=1
    assert len(prefix)<=384
    kv=[[] for _ in net.blocks]
    x=torch.tensor([prefix],device=device)
    pos=0
    tokens=[]
    status='limit'
    for j in range(128):
        scores=net(x,kv,pos)[0,-1]
        scores[:2]=-torch.inf
        if not j:scores[2]=-torch.inf
        k=int(scores.argmax())
        if k==2:
            status='complete'
            break
        tokens.append(k)
        pos+=x.shape[1]
        x=torch.tensor([[k]],device=device)
    text=tok.decode(tokens).strip()
    parts=[]
    for t in textdata.sentences(text):
        if loop(t) or any(signature(t)==signature(u) for u in parts):
            status='repeat-stop'
            break
        parts.append(t)
        if len(parts)==4:
            status='sentence-limit'
            break
    rendered=' '.join(parts).strip()
    if rendered:
        history[:]=history[-kept:] if kept else []
        history.append([0]+tok.encode(user).ids+[2,1]+tok.encode(rendered).ids+[2])
    return dict(text=rendered,sentences=parts,status=status,historyTurns=kept,tokens=len(tokens))
def run(wave):
    cfg,weights=archive.unpack(out/f'wave-{wave}-focused.zip')
    tok=Tokenizer.from_str(cfg['tokenizer'])
    net=WireLM(**params)
    net.load_state_dict(weights)
    net.to(device).eval()
    for panel in panels:
        dest=root/f'wave-{wave}/{panel}-bpe.json'
        rows=[]
        for row in inputs(panel):
            if row['turn']=='1':history=[]
            start=time.monotonic()
            answer=generate(net,tok,history,row['user'])
            answer['ms']=round(1000*(time.monotonic()-start))
            rows.append(answer)
        print(panel,len(rows),sum(not r['text'] for r in rows),flush=True)
        write(dest,rows)
if __name__=='__main__':run(int(sys.argv[1]))
