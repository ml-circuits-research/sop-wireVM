"""Compare fixed candidate replies on a common example set. No fitting to benchmark labels."""
import sys,os,json,hashlib
from collections import Counter
import torch,numpy as np
from torch.nn import functional as F
from fetch import base,root,work,sources
from verbal import register
register()
sys.path[:0]=[str(root.parent/'e28_scale'),str(root.parent/'e25_point')]
from assess import artifact
import likelihood as l
from panel import positions
from wirevm.reply import ReplyFields
from wirevm import reading,distribution
from wirevm.point import load_predictor
from wirevm.assistant import UNKNOWN,CONTEXT
import evaluate as e

tags=('wire6-8','wire12-8','point6-8','point12-8','circuit6-8','circuit12-8')

def models(names):
    nets={}
    codec=None
    for name in names:
        if name.startswith('circuit'):nets[name]=e.load(artifact(name))
        else:
            with distribution.directory(artifact(name)) as folder:
                c,nets[name],_=load_predictor(folder)
            if codec is not None:assert c.ids==codec.ids
            codec=c
    return codec,nets

def prepare(ts,codec,enc):
    # Reserve the same prompt suffix for every alternative. No gold label used.
    t,*opts=ts
    remaining=CONTEXT+1-max(map(positions,opts))
    if remaining<4:return None
    prefix=t.copy()
    while positions(prefix)>remaining and len(prefix['circuits'])>1:
        prefix['circuits']=prefix['circuits'][1:]
        prefix['texts']=prefix['texts'][1:]
    if positions(prefix)>remaining:return None
    examples=[]
    for opt in opts:
        x,=codec.chunks([prefix,opt],score_from=positions(prefix)+1)
        assert len(x[0])<=CONTEXT and len(x[1])==positions(opt)-1
        examples.append(x)
    unknown=any(codec.ids[UNKNOWN] in y for _,labels in examples for _,y,_ in labels)
    return examples,enc.reply(prefix['circuits']),[enc.reply(v['circuits']) for v in opts],unknown,len(t['circuits'])>len(prefix['circuits'])

def score(group,nets,codec):
    candidates=[v for _,row,_ in group for v in row[0]]
    roles=torch.zeros((len(group),1),dtype=torch.long,device=l.a.DEVICE)
    contexts=torch.as_tensor(np.stack([row[1] for _,row,_ in group]),device=l.a.DEVICE)
    targets=torch.as_tensor(np.stack([v for _,row,_ in group for v in row[2]]),device=l.a.DEVICE)
    ids=torch.as_tensor([i for i,(_,row,_) in enumerate(group) for _ in row[2]],device=l.a.DEVICE)
    result={}
    for tag,net in nets.items():
        if tag.startswith('circuit'):
            pred=net(contexts[:,None],roles)
            costs=(1-F.cosine_similarity(pred[ids],targets)).cpu().numpy()
        else:
            # Bound the logits matrix for the expanded literal vocabulary.
            chunks=[]
            part=[]
            n=0
            for row in candidates:
                m=sum(len(y) for _,y,_ in row[1])
                if part and n+m>1800:
                    chunks.append(l.score(net,codec,part))
                    part=[]
                    n=0
                part.append(row)
                n+=m
            if part:chunks.append(l.score(net,codec,part))
            z=np.concatenate(chunks)
            costs=z[:,0]/z[:,1]
        assert np.isfinite(costs).all()
        result[tag]=np.split(costs,np.cumsum([len(row[0]) for _,row,_ in group])[:-1])
    for j,(i,row,gold) in enumerate(group):
        yield [i,gold,row[3],row[4],{k:v[j].tolist() for k,v in result.items()}]

def credit(costs,gold):
    x=np.asarray(costs)
    tied=x<=x.min()+1e-7
    return float(tied[gold]/tied.sum())

def summary(rows,tags,total):
    outcomes={t:np.array([credit(x[4][t],x[1]) for x in rows]) for t in tags}
    report=dict(n=len(rows),total=total,unknown=sum(x[2] for x in rows),truncated=sum(x[3] for x in rows),
                uniform=float(np.mean([1/len(x[4][tags[0]]) for x in rows])),
                majority=max(Counter(x[1] for x in rows).values())/len(rows),
                accuracy={t:float(v.mean()) for t,v in outcomes.items()},paired={})
    for k in ('wire','point','circuit'):
        if k+'12-8' not in outcomes:continue
        delta=outcomes[k+'12-8']-outcomes[k+'6-8']
        rng=np.random.default_rng(732)
        samples=np.concatenate([rng.choice(delta,(100,len(delta))).mean(1) for _ in range(20)])
        report['paired'][k]=dict(delta=float(delta.mean()),interval=np.quantile(samples,[.025,.975]).tolist())
    return report

@torch.inference_mode()
def run(smoke=False):
    torch.set_num_threads(1)
    names=('wire','point','circuit1') if smoke else tags
    codec,nets=models(names)
    enc=ReplyFields(8192,reading.declared_schema())
    for name in sources:
        if name in ('LAMBADA','BrainTeaser-SP'):continue
        file=work/(name+'-results.json')
        if not smoke and file.exists():continue
        group=[]
        scored=[]
        skipped=Counter()
        total=0
        for line in (work/(name+'.jsonl')).open():
            i,ts,gold=json.loads(line)
            total+=1
            if not all(t['circuits'] and all(t['circuits']) for t in ts):
                skipped['reader']+=1
                continue
            row=prepare(ts,codec,enc)
            if row is None:
                skipped['length']+=1
                continue
            group.append((i,row,gold))
            if len(group)==12:
                scored.extend(score(group,nets,codec))
                group=[]
                if smoke:break
        if group:scored.extend(score(group,nets,codec))
        assert len(scored)+sum(skipped.values())==total
        stats=summary(scored,names,total)
        stats.update(skipped=dict(skipped),sha256={t:hashlib.sha256(artifact(t).read_bytes()).hexdigest() for t in names})
        if not smoke:
            (work/(name+'-costs.json')).write_text(json.dumps(scored))
            file.write_text(json.dumps(stats,indent=2)+'\n')
        print(name,len(scored),stats['accuracy'],flush=True)
        if smoke:break
if __name__=='__main__':run('--smoke' in sys.argv)
