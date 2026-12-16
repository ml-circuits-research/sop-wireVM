"""One multinomial distribution over all calls, with shared action terms computed once per state."""
from array import array
from collections import Counter
from time import monotonic
import hashlib,json,sys
import numpy as np
from wirevm.tools.terminal_choice import point,token,Model
from wirevm.tools.destinations import WIDTH,code
from mixed_data import OUT,MODEL,REPORT,STATS,bank,training,extras

def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    start=monotonic()
    acts=bank()
    (OUT/'bank.json').write_text(json.dumps(acts))
    class_ids={}
    cue_ids={}
    arg_ids={}
    labels,states,actions,refs,groups,columns=(array(t) for t in "fiiiii")
    frequencies=Counter()
    cues=array('i')
    boundaries=array('i',[0])
    print('Preparing choices',len(acts),flush=True)
    with (OUT/'points.bin').open('wb') as out:
        for i,(row,correct) in enumerate(training(acts)):
            if i%10000==0:
                print(i,'decisions',len(labels),'options',round(monotonic()-start,1),'s',flush=True)
            groups.append(len(labels))
            point(row.syntax).astype('<f4').tofile(out)
            keys=[cue_ids.setdefault(k,len(cue_ids)) for k in row.context]
            frequencies.update(keys)
            cues.extend(keys)
            boundaries.append(len(cues))
            for j,opt in enumerate(row.options):
                assert opt.prior==0.
                for arg in opt.arguments:
                    refs.append(len(labels))
                    columns.append(arg_ids.setdefault(opt.action+'#'+arg,len(arg_ids)))
                actions.append(class_ids.setdefault(opt.action,len(class_ids)))
                states.append(i)
                labels.append(float(j in correct)/len(correct))
    # A fixed context budget. Slot bindings in the VSA still include the rare values.
    keep=sorted((k for k,n in frequencies.most_common(16384) if n>=3))
    mapping=np.full(len(cue_ids),-1,np.int32)
    mapping[keep]=np.arange(len(keep))
    c=mapping[np.asarray(cues)]
    rows=np.repeat(np.arange(len(groups),dtype=np.int32),np.diff(boundaries))
    names=list(cue_ids)
    np.savez(OUT/'fit.npz',labels=labels,groups=groups,states=states,actions=actions,
        refs=refs,columns=columns,rows=rows[c>=0],indices=c[c>=0],
        classes=list(class_ids),cue_keys=np.array([token(names[k]) for k in keep],'<u8'),
        arg_keys=np.array([token(k) for k in arg_ids],'<u8'))
    (OUT/'stats.json').write_text(json.dumps(STATS))
    print(STATS,len(class_ids),len(keep),len(arg_ids),flush=True)

def train():
    import torch
    from scipy.optimize import minimize
    from scipy.sparse import csr_matrix
    torch.set_num_threads(4)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    start=monotonic()
    def tensor(x):
        return torch.as_tensor(x,device=device)
    def matrix(a):
        a=a.tocsr()
        a.sort_indices()
        return torch.sparse_csr_tensor(tensor(a.indptr),tensor(a.indices),tensor(a.data),size=a.shape,device=device)
    data=dict(np.load(OUT/'fit.npz',allow_pickle=False))
    n=len(data['groups'])
    classes=data['classes'].tolist()
    n_cues,n_actions,n_args=len(data['cue_keys']),len(classes),len(data['arg_keys'])
    count=n_cues*n_actions
    logits_index=tensor(data['states'].astype(np.int64)*n_actions+data['actions'])
    labels=tensor(data['labels'])
    states=tensor(data['states'].astype(np.int64))
    refs=tensor(data['refs'].astype(np.int64))
    columns=tensor(data['columns'].astype(np.int64))
    m=csr_matrix((np.ones(len(data['rows']),np.float32),(data['rows'],data['indices'])),shape=(n,n_cues))
    X,XT=matrix(m),matrix(m.T)
    phi=tensor(np.fromfile(OUT/'points.bin','<f4').reshape(n,WIDTH))
    codes=tensor(np.stack([code('action',name) for name in classes]))
    print(device,n,n_actions,n_cues,n_args,len(labels),flush=True)
    calls=0
    def loss(x):
        nonlocal calls
        w=tensor(x.astype('f4'))
        shared=w[:count].view(n_cues,n_actions)
        args=w[count:-WIDTH]
        v=w[-WIDTH:]
        scores=torch.sparse.mm(X,shared)+phi@(codes*v).T
        options=scores.flatten()[logits_index]
        options.index_add_(0,refs,args[columns])
        peak=w.new_full((n,),-torch.inf).scatter_reduce_(0,states,options,'amax')
        delta=options-peak[states]
        exp=delta.exp()
        z=w.new_zeros(n).index_add_(0,states,exp)
        value=z.log().sum(dtype=torch.float64)-(labels*delta).sum(dtype=torch.float64)+.5*w.square().sum(dtype=torch.float64)
        error=exp/z[states]-labels
        grouped=w.new_zeros(n*n_actions).index_add_(0,logits_index,error).view(n,n_actions)
        grad=torch.cat((torch.sparse.mm(XT,grouped).flatten(),
                        w.new_zeros(n_args).index_add_(0,columns,error[refs]),
                        ((grouped.T@phi)*codes).sum(0)))+w
        calls+=1
        if calls%10==1:
            print('loss evaluation',calls,round(value.item()/n,5),round(monotonic()-start,2),'s',flush=True)
        return value.item(),grad.cpu().numpy().astype('f8')
    result=minimize(loss,np.zeros(count+n_args+WIDTH),method='L-BFGS-B',jac=True,options={'maxiter':45})
    assert np.isfinite(result.fun) and (result.success or result.nit==45),result.message
    assert len(set(data['arg_keys']))==n_args and len(set(data['cue_keys']))==n_cues
    # Scale each column independently. No response examples in the classifier.
    shared=result.x[:count].astype('<f4').reshape(n_cues,n_actions)
    scales=np.maximum(np.abs(shared).max(0),1e-9)/127.
    compact=np.rint(shared/scales).clip(-127,127).astype('i1')
    forms=json.loads((OUT/'bank.json').read_text())
    extra=extras(forms)
    extra.update({'classes.json':json.dumps(classes).encode(),'cues.u64':data['cue_keys'].tobytes(),
                  'context.i8':compact.tobytes(),'scales.f32':scales.tobytes()})
    policy=Model(dict(zip(data['arg_keys'].tolist(),result.x[count:-WIDTH].tolist(),strict=True)),result.x[-WIDTH:])
    policy.save(MODEL,extra)
    stats=dict(training=json.loads((OUT/'stats.json').read_text()),device=device,choices=len(labels),
               observations=n,actions=classes,speech_groups=len(forms),forms=sum(len(s['forms']) for s in forms.values()),
               context_features=n_cues,argument_weights=n_args,coefficients=len(result.x),vsa=WIDTH,
               iterations=result.nit,loss_per_observation=float(result.fun/n),bytes=MODEL.stat().st_size,
               sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest())
    REPORT.write_text(json.dumps(stats,indent=2)+'\n')
    print(MODEL,stats['bytes'],round(monotonic()-start,2),'s',flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['prepare']:
        prepare()
    elif sys.argv[1:]==['train']:
        train()
    else:
        raise SystemExit('expected prepare or train')
