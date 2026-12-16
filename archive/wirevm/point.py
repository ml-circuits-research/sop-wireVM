"""pointVSA. Predict a complete SOP wire as one continuous MAP point."""
import math
import torch
from torch import nn
from torch.nn import functional as F
from .assistant import DIM,ATOM_DIM,CONTEXT
from .wirelm import Block

class PointVSA(nn.Module):
    def __init__(self,width=384,layers=6,dropout=.03):
        super().__init__()
        self.drop=nn.Dropout(dropout)
        self.proj=nn.Linear(DIM+ATOM_DIM,width)
        self.pos=nn.Embedding(CONTEXT,width)
        nn.init.normal_(self.pos.weight,std=.03)
        self.blocks=nn.Sequential(*(Block(width,width//64) for _ in range(layers)),nn.LayerNorm(width))
        self.out=nn.Linear(width,DIM)

    def encode(self,x):
        return self.blocks(self.proj(self.drop(x))+self.pos(torch.arange(x.shape[1],device=x.device)))

    def project(self,h):
        return F.normalize(self.out(h).float(),dim=-1)*math.sqrt(DIM)

    def forward(self,x):
        return self.project(self.encode(x)[:,-1])

    def objective(self,x,rows,cols,ends,end_point,auxiliary=None):
        # The final marker is absent from a shifted training input. Every other
        # target is already the next causal input, even across sentence boundaries.
        targets=x[rows,(cols+1).clamp_max(x.shape[1]-1),:DIM].float()
        targets=torch.where(ends[:,None],end_point[:DIM],targets)
        predicted=self.project(self.encode(x.float())[rows,cols])
        loss=1-F.cosine_similarity(predicted,targets,dim=-1).mean()
        return loss if auxiliary is None else loss+auxiliary(predicted)


def load_predictor(folder):
    import json,zipfile
    from . import assistant,archive
    with zipfile.ZipFile(folder/'assistant.zip') as src:
        cfg=json.loads(src.read('config.json'))
    if cfg.get('architecture')!='pointVSA-v1':
        return assistant.load(folder)
    if not cfg.get('pure'):
        raise ValueError('pointVSA requires VSA inputs')
    cfg,state=archive.unpack(folder/'assistant.zip')
    cls=ReboundPoint if cfg.get('rebind') else AttentionPoint if cfg.get('attention') else PointVSA
    net=cls(cfg['width'],cfg['layers'])
    net.load_state_dict(state)
    codec=assistant.Codec(cfg['schema'],cfg['vocab'],None,copy_values=cfg.get('copy_values'))
    return codec,net.to(assistant.DEVICE).eval(),cfg['epoch']

class AttentionPoint(PointVSA):
    """Mix the projected point with prior VSA points through a single learned attention head."""
    def __init__(self,width=384,layers=6,dropout=.03):
        super().__init__(width,layers,dropout)
        self.query=nn.Linear(width,96)
        self.source=nn.Linear(width,96)
        self.fresh=nn.Linear(width,1)

    def attention(self,h):
        scores=self.query(h) @ self.source(h).transpose(1,2)/math.sqrt(self.query.out_features)
        future=torch.ones(scores.shape[-2:],dtype=torch.bool,device=h.device).triu(1)
        return torch.cat([self.fresh(h),scores.masked_fill(future,-torch.inf)],dim=-1)

    def points(self,x,h):
        weights=self.attention(h).float().softmax(-1)
        pred=self.project(h)*weights[:,:,:1]+weights[:,:,1:] @ x[:,:,:DIM].float()
        return F.normalize(pred,dim=-1)*math.sqrt(DIM)

    def forward(self,x):
        return self.points(x,self.encode(x))[:,-1]

class ReboundPoint(AttentionPoint):
    """Learn a role change as a diagonal binding plus a bundle, without a slot decoder."""
    def __init__(self,width=384,layers=6,dropout=.03):
        super().__init__(width,layers,dropout)
        self.transform=nn.Sequential(nn.Linear(width*2,64),nn.SiLU(),nn.Linear(64,DIM*2))

    def change(self,h,source_h,p):
        code,bundle=self.transform(torch.cat([h,source_h],-1)).float().chunk(2,-1)
        return F.normalize(code*p+bundle,dim=-1)*math.sqrt(DIM)

    def points(self,x,h):
        weights=self.attention(h).float().softmax(-1)
        prior=weights[:,:,1:]
        conditional=prior/prior.sum(-1,keepdim=True).clamp_min(1e-12)
        source=self.change(h,conditional @ h.float(),conditional @ x[:,:,:DIM].float())
        pred=weights[:,:,:1]*self.project(h)+prior.sum(-1,keepdim=True)*source
        return F.normalize(pred,dim=-1)*math.sqrt(DIM)
