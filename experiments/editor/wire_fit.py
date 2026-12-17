"""Identical input turns, next-call decisions, reference constraints and batch order."""
import time,sys,math
import torch
from circuits.lineage import attributes
import torch.nn.functional as F
from safetensors.torch import save_file
from policies import EditorPolicy
from wire_data import *


class Data:
    def __init__(self):
        require_fit_checks()
        d=prepare()
        assert str(d['digest'])==fingerprint()
        self.dev=d['dev']
        self.lens=d['lens']
        if self.dev.dtype!=np.bool_ or self.dev.shape!=self.lens.shape or self.dev.all() or not self.dev.any():
            raise ValueError('Expected disjoint non-empty training and development splits')
        if VARIED:
            counts=specification()['counts']
            if (int((~self.dev).sum()),int(self.dev.sum()))!=(counts['train.turns'],counts['dev.turns']):
                raise ValueError('Unexpected numbers of training or development turns')
        self.load_arrays(d, S)

    def load_arrays(self,d,constants):
        from bind import build
        self.constants=constants
        self.per_session=d.get('columns')
        if self.per_session is not None:
            self.changed=d['changes']
            assert self.per_session.shape==(len(d['lens']),len(self.changed))
            assert (d['types'][self.per_session]==d['types'][self.changed+1]).all()
        self.dev=d['dev']
        self.lens=d['lens']
        self.starts=np.cumsum(self.lens)-self.lens
        self.wire=d['wire']
        self.gold=d['gold']
        self.actions=np.bincount(self.gold[:,0])
        self.before=np.cumsum(self.actions)-self.actions
        self.types=d['types']
        self.sizes=d['sizes']
        self.vectors=torch.from_numpy(build(d)).cuda()
        big=np.zeros((len(self.sizes),max(self.sizes)),np.int16)
        start=np.cumsum(self.sizes)-self.sizes
        for i in range(big.shape[1]):
            mask=self.sizes>i
            big[mask,i]=d['features'][start[mask]+i,2]
        self.terms=torch.from_numpy(big).cuda()

    def indices(self,valid,epoch):
        return np.flatnonzero(self.dev==valid)

    def order(self,valid,epoch):
        rng=np.random.default_rng(331+epoch)
        idx=self.indices(valid,epoch)
        if not len(idx):raise ValueError('Empty batch schedule')
        rng.shuffle(idx)
        idx=idx[np.argsort(self.lens[idx]//8,kind='stable')]
        groups=[idx[i:i+256] for i in range(0,len(idx),256)]
        rng.shuffle(groups)
        return groups

    def batch(self,idx):
        S=self.constants
        n=self.lens[idx]
        grid=np.arange(max(n))
        ids=self.wire[np.where(grid<n[:,None],self.starts[idx,None]+grid,0)]
        ids[grid>=n[:,None]]=0
        if self.per_session is None:
            keys,inv=np.unique(np.concatenate([np.arange(S+1),ids.ravel()]),return_inverse=True)
            inv=inv[S+1:].reshape(ids.shape)
        else:
            # Remap the affected static cells along with each sequence in this
            # batch. All wire types and legality masks stay unchanged.
            fields=self.per_session[idx]
            keys,index=np.unique(np.concatenate([np.arange(S+1),fields.ravel(),ids.ravel()]),return_inverse=True)
            static=np.broadcast_to(np.arange(1,S+1),(len(ids),S)).copy()
            static[:,self.changed]=index[S+1:S+1+fields.size].reshape(fields.shape)
            inv=(index[-ids.size:].reshape(ids.shape),static)
        kinds=np.concatenate([np.broadcast_to(self.types[1:S+1],(len(ids),S)),self.types[ids]],axis=1)
        length=self.actions[idx]
        a,j=np.where(np.arange(max(length))<length[:,None])
        labels=self.gold[self.before[idx[a]]+j]
        def gpu(x):
            if isinstance(x,tuple):return tuple(gpu(v) for v in x)
            return torch.as_tensor(x,dtype=torch.long,device='cuda')
        where=gpu(keys)
        return (self.vectors[where],self.terms[where].long(),gpu(self.sizes[keys])),gpu(inv),gpu(kinds),gpu(a),gpu(labels)


def loss(m,b):
    encoding,ids,types,rows,target=b
    with torch.autocast('cuda',dtype=torch.bfloat16):
        table=m.embed(*encoding)
        ops,slots=m(table,ids,types,rows,target[:,1],target[:,2])
        term=F.cross_entropy(ops,target[:,2],reduction='sum')
        args=F.cross_entropy(slots.flatten(0,1),target[:,3:].flatten(),ignore_index=-1,reduction='sum')
        value=(term+args)/len(rows)
    with torch.no_grad():
        hit=(ops.argmax(-1)==target[:,2]) & ((slots.argmax(-1)==target[:,3:]) | (target[:,3:]<0)).all(-1)
        failed=torch.zeros(len(types),device='cuda',dtype=torch.long)
        failed.index_add_(0,rows,(~hit).long())
        stats=torch.stack([term.detach().float(),args.detach().float(),hit.sum().float(),(failed==0).sum().float()])
    return value,stats,len(rows)


def run(mode,epochs,data,*,catalog=None,folder=WORK,metadata=attributes,keep_passes=False):
    torch.manual_seed(731)
    m=EditorPolicy(mode,catalog=catalog).cuda()
    lr=.0016 if mode=='toolVSS' else .0008
    params=list(m.parameters())
    count=sum(p.numel() for p in params)
    optimizer=torch.optim.AdamW(params,lr=lr,weight_decay=.01,fused=True)
    total=epochs*len(data.order(False,0))
    print(mode,count,'parameters',total,'updates',time.ctime(),flush=True)
    start=time.monotonic()
    step=0
    best=float('inf')
    records=[]
    for ep in range(epochs):
        stats={'epoch':ep+1,'mode':mode,'parameters':count}
        for valid in [False,True]:
            m.train(not valid)
            t=time.monotonic()
            aggregate=torch.zeros(4,device='cuda')
            decisions=turns=0
            for indices in data.order(valid,ep if not valid else 0):
                pack=data.batch(indices)
                if not valid:
                    step+=1
                    warm=300
                    coeff=step/warm if step<=warm else .12+.88*.5*(1+math.cos(math.pi*(step-warm)/(total-warm)))
                    optimizer.param_groups[0]['lr']=lr*coeff
                    optimizer.zero_grad(set_to_none=True)
                with torch.set_grad_enabled(not valid):
                    objective,values,n=loss(m,pack)
                aggregate+=values
                decisions+=n
                turns+=len(indices)
                if not valid:
                    objective.backward()
                    torch.nn.utils.clip_grad_norm_(params,1.)
                    optimizer.step()
                    if step in (1,10,50) or step%250==0:
                        avg=aggregate.cpu().tolist()
                        elapsed=time.monotonic()-start
                        print(mode,step,round(sum(avg[:2])/decisions,4),round(avg[3]/turns,3),
                              'elapsed',round(elapsed,2),'est_min_left',round(elapsed*(total-step)/(60*step),1),flush=True)
                        if not math.isfinite(sum(avg)):
                            raise ValueError('nonfinite loss')
            a,b,h,q=aggregate.cpu().tolist()
            stats['dev' if valid else 'train']=dict(nll=(a+b)/decisions,steps=decisions,turns=turns,
                correct=int(h),teacher_forced_exact=int(q),seconds=time.monotonic()-t)
        score=stats['dev']['nll']
        if keep_passes or score<best:
            best=score
            stem=mode+f"-pass{ep+1}" if keep_passes else mode
            save_file(m.state_dict(),str(folder/(stem+'.next')),metadata=metadata(mode,epochs,ep+1))
            os.replace(folder/(stem+'.next'),folder/(stem+'.safetensors'))
        records.append(stats)
        print(stats,flush=True)
        (folder/(mode+'-fit.json')).write_text(json.dumps(records,indent=2))

if __name__=='__main__':
    data=Data()
    for mode in (['toolVSS','wireVSS'] if sys.argv[1]=='both' else [sys.argv[1]]):
        run(mode,int(sys.argv[2]),data)
