"""One traversal. Give both heads the same complete supervised positions, including window ends."""
from collections import Counter
from pathlib import Path
import hashlib,json,math,os,random,shutil,sys,time
import numpy as np
import torch
from torch.nn import functional as F
from torch.utils.data import DataLoader,IterableDataset,get_worker_info
from wirevm import assistant as a,archive,corpus,reading,distribution
from wirevm.point import PointVSA
from wirevm.stream import convert
root=Path(__file__).resolve().parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))
work=base/'e28/paired'
prior=root.parent/'e16_transfer'
sys.path[:0]=[str(prior),str(root.parent/'e25_point'),str(root.parent/'e13_dialogue')]
from adapt import blocks
from alignment import Aligned
from modules import sources

class Recorded(a.Codec):
    def rows(self,turns):
        self.future=[]
        for item in super().rows(turns):
            if item[2]:self.future.append(item[0][:a.DIM])
            yield item

    def examples(self,turns):
        cursor=0
        for x,labels in self.chunks(turns):
            # A shifted input omits the last label, which may be a real wire on a long turn.
            future=np.asarray(self.future[cursor:cursor+len(labels)],dtype=np.float16)
            assert len(future)==len(labels)
            cursor+=len(labels)
            idx=np.array([i+1 for i,_,_ in labels])
            keep=idx<len(x)
            assert np.array_equal(future[keep],x[idx[keep],:a.DIM])
            yield x,labels,future
        assert cursor==len(self.future)

def batches(rows,rng):
    rows.sort(key=lambda r:len(r[0]))
    starts=list(range(0,len(rows),32))
    rng.shuffle(starts)
    for i in starts:
        group=rows[i:i+32]
        yield a.pack_batch([(x,y) for x,y,_ in group],device='cpu'),torch.from_numpy(np.concatenate([z for _,_,z in group]))

class Data(IterableDataset):
    def __init__(self,names,vocab,schema,seed):
        self.names,self.vocab,self.schema,self.seed=names,vocab,schema,seed
    def __iter__(self):
        i=get_worker_info().id
        name=self.names[i]
        rng=random.Random(self.seed+i)
        codec=Recorded(self.schema,self.vocab,None,build_book=False)
        rows=[]
        counts=Counter()
        for uid,split,ts in corpus.load(name):
            if split!='train' or not all(all(t['circuits']) for t in ts):continue
            turns=convert(ts)
            if not any(t['role']=='assistant' for t in turns):continue
            counts.update(items=1,wires=sum(s.count('\n')+1 for t in ts for s in t['circuits']))
            rows.extend(codec.examples(turns))
            if len(rows)>=192:
                yield from batches(rows,rng)
                rows=[]
        yield from batches(rows,rng)
        yield name,dict(counts)

def practice(stage,codec):
    spec=sources()
    mapping=work/'batches'
    mapping.mkdir(exist_ok=True)
    for name in spec:
        path=(base/('e16' if name.startswith('scale-') else 'e18')/'batches'/name).resolve()
        assert path.is_dir()
        if not (mapping/name).exists():(mapping/name).symlink_to(path,target_is_directory=True)
        assert (mapping/name).resolve()==path
    for batch in blocks({'sources':spec},stage=='mixed',random.Random(37),mapping):
        x,r,c,actions=batch[:4]
        end=actions[:,0]==codec.ids[a.TURN]
        assert ((c+1<x.shape[1])|end).all()
        y=x[r,(c+1).clamp_max(x.shape[1]-1),:a.DIM]
        y[end]=torch.tensor(codec.control('end:turn')[:a.DIM],dtype=y.dtype)
        yield batch,y

def save(nets,stage,step,vocab,schema):
    for kind,net in nets.items():
        folder=work/(kind+'-'+stage)
        folder.mkdir(exist_ok=True)
        archive.pack(folder/'assistant.zip',net,int8=True,architecture='pointVSA-v1' if kind=='point' else 'assistant-v1',
                     width=384,layers=6,steps=step,epoch=step,vocab=vocab,schema=schema,pure=True,meaning=False)
        shutil.copy(base/'models/e18/wave-22/brief/decodeNL.zip',folder/'decodeNL.zip')
        distribution.build(folder,folder/'chat.zip')

def main():
    assert a.DEVICE=='cuda'
    torch.set_num_threads(1)
    work.mkdir(exist_ok=True,parents=True)
    vocab=json.loads((base/'models/e16/current/vocab.json').read_text())
    schema=reading.declared_schema()
    codec=a.Codec(schema,vocab,None)
    names=json.loads((prior/'train.json').read_text())['planned']
    assert len(names)==len(set(names))==153
    plan=[(f'wave-{i//4+1:02d}',names[i:i+4]) for i in range(0,len(names),4)]+[('mixed',[]),('focused',[])]
    torch.manual_seed(371)
    nets={'wire':Aligned(384,6,dropout=.1,pure=True).cuda()}
    torch.manual_seed(371)
    nets['point']=PointVSA(dropout=.1).cuda()
    opts={k:torch.optim.AdamW(n.parameters(),lr=.0005,betas=(.9,.98),weight_decay=.04,fused=True) for k,n in nets.items()}
    path=work/'resume.pt'
    report=[]
    if path.exists():
        state=torch.load(path,map_location='cpu',weights_only=True)
        assert state['schema']==schema and state['vocab']==vocab and state['plan']==plan
        report=state['report']
        for k in nets:
            nets[k].load_state_dict(state['nets'][k])
            opts[k].load_state_dict(state['opts'][k])
        torch.cuda.set_rng_state(state['gpu'])
        del state
    step=sum(r['steps'] for r in report)
    for index,(stage,group) in enumerate(plan):
        if index<len(report):continue
        assert shutil.disk_usage(work).free>6*1024**3
        data=DataLoader(Data(group,vocab,schema,371+index*4),batch_size=None,num_workers=len(group),
                        multiprocessing_context='spawn',prefetch_factor=2) if group else practice(stage,codec)
        start=time.monotonic()
        counts=Counter()
        records={}
        digest=hashlib.sha256()
        for batch,y in data:
            if isinstance(batch,str):
                records[batch]=y
                continue
            step+=1
            actions=batch[3][:,0]
            digest.update(batch[3].numpy().tobytes())
            digest.update(batch[4].numpy().tobytes())
            counts.update(steps=1,windows=len(batch[0]),positions=len(actions),
                          target_wires=int(((actions!=codec.ids[a.SENT])&(actions!=codec.ids[a.TURN])).sum()))
            x=tuple(t.cuda(non_blocking=True) for t in batch)
            y=y.cuda(non_blocking=True)
            assert len(y)==len(x[1])
            rate=.0005*min(step/500,1.,math.sqrt(18000/step)) if group else (.00015 if stage=='mixed' else .00008)
            for kind,net in nets.items():
                opt=opts[kind]
                opt.param_groups[0]['lr']=rate
                opt.zero_grad(set_to_none=True)
                with torch.autocast('cuda',dtype=torch.bfloat16):
                    if kind=='point':
                        pred=net.project(net.encode(x[0].float())[x[1],x[2]])
                        loss=1-F.cosine_similarity(pred,y.float(),dim=-1).mean()
                    else:
                        loss=net.objective(x if not group else (*x,x[1][:0],x[2][:0],y[:0]),codec.book)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                counts[kind]+=loss.item()
            if step%200==0 or counts['steps']==1:
                print(stage,step,counts['target_wires'],*[round(counts[k]/counts['steps'],5) for k in nets],round(time.monotonic()-start,1))
        assert set(records)==set(group)
        if stage in ('wave-10','wave-22','wave-39','mixed','focused'):save(nets,stage,step,vocab,schema)
        row=dict(stage=stage,seconds=round(time.monotonic()-start,2),sources=records,labels=digest.hexdigest(),**counts)
        report.append(row)
        torch.save(dict(report=report,plan=plan,schema=schema,vocab=vocab,nets={k:n.state_dict() for k,n in nets.items()},
                       opts={k:o.state_dict() for k,o in opts.items()},gpu=torch.cuda.get_rng_state()),path.with_suffix('.tmp'))
        path.with_suffix('.tmp').replace(path)
        (work/'progress.tmp').write_text(json.dumps(report,indent=2)+'\n')
        (work/'progress.tmp').replace(work/'progress.json')
        print('saved',row)
        if stage=='wave-39':
            assert sum(r['target_wires'] for r in report)==47755265
            assert sum(s['wires'] for r in report for s in r['sources'].values())==99397898
if __name__=='__main__':main()
