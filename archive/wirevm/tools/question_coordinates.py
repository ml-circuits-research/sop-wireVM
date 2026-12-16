"""Score whole structured requests. Only training sees the target field incidences."""
import numpy as np
import torch
from torch import nn

from .destinations import WIDTH
from .intervention import Kind


def public_requests(menu):
    if not menu.choices or menu.choices[0].kind!=Kind.STOP:
        raise ValueError('a stop option is required')
    return [0]+[k for k,a in enumerate(menu.choices) if a.kind==Kind.REQUEST]


def field_links(choices,target,width):
    """Represent the service-qualified fields of a demonstration across all choices."""
    result=np.zeros((len(choices),width),np.uint8)
    if target is None:
        return result
    if target.kind!=Kind.REQUEST or target not in choices or len(target.fields)>width:
        raise ValueError('expected an offered request')
    for k,f in enumerate(target.fields):
        result[:,k]=[a.kind==Kind.REQUEST and a.service==target.service and f in a.fields
                     for a in choices]
    return result


def loss(logits,target,links=None):
    exact=nn.functional.cross_entropy(logits,target,reduction='none')
    if links is None:
        return exact.mean()
    logp=logits.log_softmax(-1)
    present=links.any(1)
    # A padded field sums the entire distribution. An empty logsumexp would give NaN gradients.
    support=links|~present[:,None,:]
    marginal=torch.logsumexp(logp[:,:,None].masked_fill(~support,-torch.inf),dim=1)
    extra=-marginal.masked_fill(~present,0.).sum(1)/present.sum(1).clamp_min(1)
    return (exact+extra).mean()


class QuestionScorer(nn.Module):
    def __init__(self,inputs):
        super().__init__()
        self.register_buffer('center',torch.zeros(inputs))
        self.register_buffer('scale',torch.ones(inputs))
        self.encode=nn.Sequential(nn.Linear(inputs,64),nn.SiLU(),nn.Linear(64,64),nn.SiLU())
        self.point=nn.Sequential(nn.Linear(2*WIDTH,64),nn.LayerNorm(64),nn.Tanh())
        self.query=nn.Sequential(nn.Linear(192,96),nn.SiLU())
        self.energy=nn.Sequential(nn.Linear(160,64),nn.SiLU(),nn.Linear(64,1))
        self.stop=nn.Linear(96,1)

    @torch.no_grad()
    def prepare(self,features):
        x=features.asinh()
        self.center.copy_(x.mean(0))
        scale=x.std(0,correction=0)
        self.scale.copy_(torch.where(scale>1.e-5,scale,1.))

    def forward(self,point,x,mask):
        local=self.encode((x.asinh()-self.center)/self.scale)
        mean=local.masked_fill(~mask[...,None],0.).sum(1)/mask.sum(1,keepdim=True).clamp_min(1)
        peak=local.masked_fill(~mask[...,None],-torch.inf).amax(1)
        context=self.query(torch.cat((mean,peak,self.point(point)),dim=-1))
        actions=torch.cat((local[:,1:],context[:,None].expand(-1,x.shape[1]-1,-1)),dim=-1)
        scores=self.energy(actions).squeeze(-1)
        return torch.cat((self.stop(context),scores),1).masked_fill(~mask,-torch.inf)

    def save(self,path):
        np.savez_compressed(path,**{k:t.cpu().numpy() for k,t in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as data:
            model=cls(len(data['center']))
            model.load_state_dict({k:torch.from_numpy(data[k]) for k in data.files})
        return model.eval()


@torch.inference_mode()
def request_index(models,point,menu):
    keys=public_requests(menu)
    x=torch.from_numpy(menu.features[keys])[None]
    visible=torch.ones(x.shape[:2],dtype=torch.bool)
    message=torch.from_numpy(point)[None]
    out=torch.stack([net(message,x,visible).softmax(-1)[0] for net in models]).mean(0)
    if not torch.isfinite(out).all() or (out==out.max()).sum().item()!=1:
        return 0
    return keys[int(out.argmax())]
