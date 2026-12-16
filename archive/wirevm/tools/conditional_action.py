"""Separate the operation being requested from the evidence supporting its arguments."""
from dataclasses import dataclass

import numpy as np
import torch

from .operation_changes import assignment_batch, unique_choices


@dataclass(frozen=True)
class Alternatives:
    revised: object
    original: object

    @property
    def available(self):
        a,b = self.revised,self.original
        return a.complete,b.complete and (not a.complete or a.values!=b.values)

    def choice(self,version):
        if version not in (1,2) or not self.available[version-1]:
            raise ValueError('missing or duplicate argument set')
        return self.revised if version==1 else self.original

    def label(self,target):
        for i,ok in enumerate(self.available,1):
            if ok and self.choice(i).values==target:
                return i
        return 0


def observation(space,revised,chosen,probs):
    old = space.original
    prior = space.targets(old.values)
    # Confidence summaries apply to the source-bearing assignment, even for optional roles.
    def summary(indices):
        confidence = [float(p[i]) for p,i in zip(probs,indices,strict=True)]
        records = [item for a,i in zip(space.axes,indices,strict=True) if i for item in a.sources[i]]
        return (min(confidence,default=1.),sum(1.-p for p in confidence),
                sum(i!=0 for i in indices),len(records),
                sum(e.channel=='@call' for e in records),
                sum(e.channel=='@result' for e in records),
                sum(e.step%2==0 for e in records))
    pair = Alternatives(revised,old)
    return pair,(*pair.available,old.complete and revised.complete and old.values==revised.values,
                 len(space.axes),sum(i!=j for i,j in zip(prior,chosen,strict=True)),
                 sum(i==0 and j!=0 for i,j in zip(prior,chosen,strict=True)),
                 sum(i!=0 and j==0 for i,j in zip(prior,chosen,strict=True)),
                 *summary(chosen),*summary(prior))


@torch.inference_mode()
def alternatives(spaces,model,boundary):
    """Keep both complete assignments with their witnesses. No target argument is needed."""
    x,mask = assignment_batch(spaces,boundary)
    if x is None:
        items = [observation(s,s.original,[],[]) for s in spaces]
    else:
        scores = model(x,mask)
        if not torch.isfinite(scores).all():
            raise ValueError('non-finite evidence score')
        selected = unique_choices(scores).tolist()
        probabilities = scores.softmax(-1).numpy()
        items = []
        for s,i,p in zip(spaces,selected,probabilities,strict=True):
            n = len(s.axes)
            items.append(observation(s,s.select(i[:n]),i[:n],p[:n]))
    pairs,features = zip(*items)
    return pairs,np.asarray(features,np.float32)


class ConditionalAction(torch.nn.Module):
    """The method distribution remains supervised when all its assignments fail."""
    def __init__(self,width,both):
        super().__init__()
        from .destinations import WIDTH
        nn = torch.nn
        self.both = both
        self.register_buffer('center',torch.zeros(width))
        self.register_buffer('scale',torch.ones(width))
        self.point = nn.Sequential(nn.Linear(2*WIDTH,64),nn.LayerNorm(64),nn.Tanh())
        self.local = nn.Sequential(nn.Linear(width,64),nn.SiLU(),nn.Linear(64,64),nn.SiLU())
        self.context = nn.Sequential(nn.Linear(192,96),nn.SiLU())
        self.global_score = nn.Linear(96,2)
        self.method = nn.Sequential(nn.Linear(160,64),nn.SiLU(),nn.Linear(64,1))
        self.arguments = nn.Sequential(nn.Linear(160,64),nn.SiLU(),nn.Linear(64,3))

    @torch.no_grad()
    def prepare(self,raw):
        x = raw.asinh()
        self.center.copy_(x.mean(0))
        sigma = x.std(0,correction=0)
        self.scale.copy_(torch.where(sigma>1.e-5,sigma,1.))

    def forward(self,point,features,mask):
        local = self.local((features.asinh()-self.center)/self.scale)
        mean = local.masked_fill(~mask[...,None],0.).sum(1)/mask.sum(1,keepdim=True).clamp_min(1)
        peak = local.masked_fill(~mask[...,None],-torch.inf).amax(1)
        state = self.context(torch.cat((mean,peak,self.point(point)),dim=-1))
        features_per_method = torch.cat((local,state[:,None].expand(-1,local.shape[1],-1)),dim=-1)
        methods = self.method(features_per_method).squeeze(-1).masked_fill(~mask,-torch.inf)
        methods = torch.cat((self.global_score(state),methods),dim=-1)
        # First two features of the appended observation are valid, distinct assignments.
        valid = features[...,-21:-19].bool() & mask[...,None]
        if not self.both:
            valid[...,1] = False
        assignments = self.arguments(features_per_method)
        valid = torch.cat((torch.ones_like(mask[...,None]),valid),-1)
        return methods,assignments.masked_fill(~valid,-torch.inf)

    def loss(self,methods,arguments,targets):
        import torch.nn.functional as F
        method,version = targets.unbind(1)
        if not self.both:
            version = version.masked_fill(version==2,0)
        # A real method remains a positive even when both assignments are unsupported.
        local = arguments[torch.arange(len(method),device=method.device),(method-2).clamp_min(0)]
        second = F.cross_entropy(local,version,reduction='none')
        return F.cross_entropy(methods,method)+(second*(method>=2)).mean()

    @staticmethod
    def combine(methods,arguments):
        """Return log probabilities for silence, unavailable and pairs within each method."""
        route = methods.log_softmax(-1)
        conditional = arguments.log_softmax(-1)
        joint = route[:,2:,None]+conditional
        unknown = torch.cat((route[:,1:2],joint[...,0]),-1).logsumexp(1,keepdim=True)
        return torch.cat((route[:,:1],unknown,joint[...,1:].flatten(1)),dim=-1)

    def save(self,path):
        np.savez_compressed(path,both=self.both,**{k:v.detach().cpu().numpy()
                                                  for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as z:
            model=cls(len(z['center']),bool(z['both']))
            model.load_state_dict({k:torch.from_numpy(z[k]) for k in z.files if k!='both'})
        return model.eval()


def concrete_arms(scores,transaction):
    """Select a concrete proposal, and the same proposal with the priced read constraint."""
    from .joint_transition import TransitionScorer
    best = TransitionScorer.choose(scores)
    method = (best-2).clamp_min(0)//2
    tx = transaction.gather(1,method[:,None]).squeeze(1)
    p = scores.gather(1,best[:,None]).squeeze(1).exp()
    issue = (best>=2)&~tx&(2*p-1>scores[:,0].exp())
    return torch.stack((best,best.masked_fill(~issue,0)),1)


def selected(pairs,index):
    if index in (0,1):
        return None
    if index<2 or index>=2+2*len(pairs):
        raise ValueError('unknown decision')
    method,version = divmod(index-2,2)
    return pairs[method].choice(version+1)


@torch.inference_mode()
def current_options(policy,history,names,read,table,model,boundary):
    """Only observed operations and their results can appear between user messages."""
    from .joint_transition import transitions
    from .operation_changes import ObservationFrame
    if any(text or sop for text,sop,_ in history[1::2]):
        raise ValueError('system speech is outside this policy')
    binding = names.alternate(history,names.episode(history),read)
    options = transitions(policy,history,binding_view=binding)
    frame = ObservationFrame(policy,binding,table)
    spaces = [frame.project(d) for d in options.decisions]
    pairs,evidence = alternatives(spaces,model,boundary)
    point = torch.from_numpy(policy.base.policy.catalog.encode(history[-1][1])[0])[None]
    x = torch.from_numpy(np.concatenate((options.features,evidence),axis=1))[None]
    return pairs,point,x


@torch.inference_mode()
def propose(model,pairs,point,x,*,read_only=True):
    """Return an evidence-bearing proposal for review. Never execute an operation."""
    if x.shape[:2]!=(1,len(pairs)) or not pairs:
        raise ValueError('expected a single menu')
    mask = torch.ones(x.shape[:2],dtype=torch.bool)
    scores = model.combine(*model(point,x,mask))
    if not torch.isfinite(scores[:,:2]).all():
        return None
    idx = concrete_arms(scores,x[...,4].bool())[0,int(read_only)].item()
    return selected(pairs,idx)
