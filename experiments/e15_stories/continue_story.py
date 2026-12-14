"""Fixed greedy continuation examples with no user/assistant exchange or repetition filter."""
import argparse
from pathlib import Path
import json
import shutil
import re
from tokenizers import Tokenizer
import torch
from wirevm import assistant as a,archive
from wirevm.converse import Chat
from wirevm.decode_vsa import Prefix
from wirevm.compose import materialize
from compare import data,root,WireLM

@torch.inference_mode()
def generate(chat,t):
    chat.reset()
    # Same initial state as a TinyStories training document, omitting the end of turn.
    for point,source,_ in list(chat.codec.rows([dict(role='assistant',circuits=t['circuits'][:3])]))[:-1]:
        chat.append(point,source)
    prefix=Prefix(chat.codec.enc,chat.decoder.limit)
    current=[]
    sop=[]
    text=[]
    drift=0
    status='limit'
    for _ in range(54):
        try:point=chat.predict(prefix,True)
        except ValueError as exc:
            status=str(exc)
            break
        if len(point)==1 and point==a.TURN:
            status='end'
            break
        if len(point)==1 and point==a.SENT:
            circuit=materialize(current)
            sop.append(circuit)
            text.append(chat.realize.decode(circuit)[0])
            chat.append(chat.codec.control('end:sentence'))
            if len(sop)==3:
                status='sentences'
                break
            prefix=Prefix(chat.codec.enc,chat.decoder.limit)
            current=[]
            continue
        vector,proposed=point
        hit=chat.decoder.wire(vector,prefix)
        if hit is None:
            status='decode'
            break
        entry,proposal=hit
        drift+=int(proposed!=entry)
        current.append(entry)
        prefix.append(*entry,proposal)
        chat.append(chat.codec.point(proposal[0],[v for _,kind,v in entry[1] if kind=='str']))
    return dict(text=' '.join(text),status=status,drift=drift,circuits=sop)

@torch.inference_mode()
def tokens(net,tok,s):
    seq=[0]+tok.encode(s).ids
    start=0
    cache=[[] for _ in net.blocks]
    generated=[]
    for _ in range(72):
        logits=net(torch.tensor([seq],device=a.DEVICE),cache,start)[0,-1]
        next_id=logits.argmax().item()
        if next_id==1:break
        generated.append(next_id)
        start+=len(seq)
        seq=[next_id]
    text=tok.decode(generated).strip()
    return ' '.join(re.split(r'(?<=[.!?])\s+',text)[:3])

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('tag')
    args=ap.parse_args()
    folder=args.models/'e15'/args.tag
    shutil.copy(args.models/'decoder-scale/decodeNL.zip',folder/'decodeNL.zip')
    chat=Chat(folder)
    cfg,weights=archive.unpack(folder/'token.zip')
    net=WireLM(cfg['vocab'],6,384,6,512).to(a.DEVICE).eval()
    net.load_state_dict(weights)
    tok=Tokenizer.from_file(str(folder.parent/'tokenizer.json'))
    rows=[]
    held={uid:t for uid,sp,t in data('stories-spacy-v1') if sp=='test'}
    import csv
    with (root/'init.csv').open() as f:
        ids=list(dict.fromkeys(r['pair'].split('-')[0] for r in csv.DictReader(f)))
    for uid in ids[:12]:
        t=held[uid]
        lead=' '.join(t['texts'][:3])
        r=dict(uid=uid,lead=lead,wire=generate(chat,t),bpe=tokens(net,tok,lead))
        rows.append(r)
        print(uid,r['wire']['status'],r['wire']['text'][:86],r['bpe'][:86],flush=True)
    (root/(args.tag+'-samples.json')).write_text(json.dumps(rows,indent=2)+'\n')
