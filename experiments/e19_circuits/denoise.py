"""A decoder ablation. Keep the whole-reply predictor unchanged and feed only its output to Denoise."""
from collections import Counter
from hashlib import sha256
import json,sys,time
from pathlib import Path
import numpy as np
import torch

from train import DEVICE,Module,folder,plan,names,root,base,write,signature,reading,archive
from wirevm.point_denoise import Denoise


def train(dim,kind="gaussian"):
    seed=37
    torch.manual_seed(seed)
    rng=np.random.default_rng(seed)
    cfg=dict(dim=dim,width=512)
    net=Denoise(**cfg).to(DEVICE)
    opt=torch.optim.AdamW(net.parameters(),lr=.0005,betas=(.9,.98),fused=DEVICE=='cuda',weight_decay=.04)
    tag='clean' if kind=='gaussian' else 'bundle'
    out=base/'models/e19'/f'{tag}-{dim}'
    report=root/f'{tag}-{dim}'
    report.mkdir(exist_ok=True)
    out.mkdir(parents=True,exist_ok=True)
    version=signature(dim,reading.declared_schema())
    doc=dict(seed=seed,corruption=kind,config=cfg,parameters=sum(p.numel() for p in net.parameters()),batch=512,stages=[])
    step=0
    for label,group in plan(1,len(names)):
        t0=time.monotonic()
        size=0
        parts=[]
        for name in group:
            data=Module(folder(dim),name,version)
            # Repeated answers keep their original frequency. No stored vector is shipped.
            ix=data.index[data.roles==1]
            assert len(ix)==data.stats['target_turns']
            parts.append(data.points[torch.as_tensor(ix,device=DEVICE)])
            size+=len(ix)
            del data
        points=torch.cat(parts)
        del parts
        total=0.
        lr=.0005 if label.startswith('base') else .00015
        for idx in torch.as_tensor(rng.permutation(size),device=DEVICE).split(512):
            step+=1
            opt.param_groups[0]['lr']=lr*min(1.,step/200)
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda',dtype=torch.bfloat16,enabled=DEVICE=='cuda'):
                loss=net.objective(points[idx].float(),kind)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            total+=float(loss.detach())*len(idx)
        del points
        record=dict(label=label,count=size,step=step,loss=round(total/size,6),seconds=round(time.monotonic()-t0,2))
        if label in ('base-1-39','mixed','focused'):
            path=out/(label+'.zip')
            archive.pack(path,net,int8=True,architecture='VSA-denoise',config=cfg)
            record.update(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())
        doc['stages'].append(record)
        print(label,size,record['loss'],record['seconds'],flush=True)
        write(report/'train.json',doc)


def load(dim,stage,tag="clean"):
    path=base/'models/e19'/f'{tag}-{dim}'/(stage+'.zip')
    cfg,state=archive.unpack(path)
    model=Denoise(**cfg['config'])
    model.load_state_dict(state)
    return model.to(DEVICE).eval()


@torch.inference_mode()
def measure(variant,labels,tag="clean",steps=1):
    import evaluate as ev
    path=root/variant
    d=json.loads((path/'train.json').read_text())
    dim=d['arguments']['dim']
    enc=ev.ReplyFields(dim,reading.declared_schema())
    decoder=ev.ReplyDecoder(enc,json.loads((base/'models/e16/current/vocab.json').read_text()))
    nl=ev.decode_nl.load(base/'models/e16/current/decodeNL.zip')
    for label in labels:
        model=ev.load(base/'models/e19'/variant/(label+'.zip'))
        for stage in (['base-1-39','mixed','focused'] if label=='focused' and tag=='clean' and steps==1 else ['focused']):
            cleaner=load(dim,stage,tag)
            def apply(x,speakers):
                point=model(x,speakers)
                for _ in range(steps):
                    point=cleaner(point)
                return point
            apply.context=model.context
            key=f'{label}-{tag}-{stage}'+(f'-x{steps}' if steps!=1 else '')
            stats=Counter()
            replies=Counter()
            for panel in ev.panels:
                us=ev.inputs(panel)
                results=ev.dialogue(apply,enc,decoder,nl,us)
                write(path/f'{panel}-{key}.json',results)
                for user,item in zip(us,results,strict=True):
                    if user['group']!='social':continue
                    text=item['text']
                    stats.update(dict(turns=1,decoded=int(bool(text)),valid=int(item['valid']),
                                      questions=int('?' in text),multi=int(len(item['sentences'])>1)))
                    replies[text]+=1
            summary=dict(stats,distinct=len(replies)-int('' in replies),frequent=replies.most_common(5))
            write(path/f'{key}.json',dict(social=summary))
            print(variant,key,summary,flush=True)


if __name__=='__main__':
    torch.set_num_threads(1)
    if sys.argv[1]=='train':train(int(sys.argv[2]),*sys.argv[3:])
    elif sys.argv[1]=='apply':measure(sys.argv[4],sys.argv[5:],sys.argv[2],int(sys.argv[3]))
    else:measure(sys.argv[1],sys.argv[2:])
