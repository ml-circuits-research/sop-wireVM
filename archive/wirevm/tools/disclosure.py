"""Rank mandatory coordinates by anticipated disclosure. No wording or execution."""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from .destinations import WIDTH, sketch, terms
from .discourse import words


def roles(schema,methods):
    fields = {(s['service_name'],f['name']):f for s in schema for f in s['slots']}
    descriptors = [np.zeros(2*WIDTH,np.float32)]
    structure = [[0.]*6]
    tokens = [(frozenset(),)*3]
    ids = np.zeros((len(methods)+1,max(len(m.required) for m in methods)),np.int32)
    for j,c in enumerate(methods):
        for r,k in enumerate(c.required):
            item = fields[c.service,k]
            name = words(k)
            description = words(item['description'])
            choices = frozenset(t for v in item['possible_values'] for t in words(v))
            tags = [('name',w) for w in sorted(name)]+[('meaning',w) for w in sorted(description)]
            tags.extend(('method',w) for w in sorted(words(c.method)))
            ids[j,r] = len(tokens)
            tokens.append((name,description,choices))
            descriptors.append(sketch([w for _,w in tags],tags,True))
            structure.append([r,r/max(1,len(c.required)-1),len(c.required),
                              item['is_categorical'],len(item['possible_values']),c.transactional])
    return ids,np.stack(descriptors),np.arcsinh(np.array(structure,np.float32)),tokens


def overlaps(sops,role_ids,tokens):
    # All three sources are sets of symbols derived from the observed prefix.
    bags = [set(terms(sop)[0]) for sop in sops]
    channels = [bags[-1],set().union(*bags[:-1:2]),set().union(*bags[1::2])]
    return [[len(bag & keys) for bag in channels for keys in tokens[idx]] for idx in role_ids]


class Disclosure(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed = nn.Sequential(nn.Linear(2*WIDTH,48),nn.LayerNorm(48),nn.Tanh())
        self.state = nn.Sequential(nn.Linear(48*3,64),nn.Tanh(),nn.Dropout(.15))
        self.read = nn.Sequential(nn.Linear(48+6+1+9,64),nn.Tanh())
        self.compare = nn.Sequential(nn.Linear(64*3,64),nn.GELU(),nn.Dropout(.15),nn.Linear(64,2))

    def forward(self,role,meta,step,history,links,*,context):
        if not context:
            history,links = torch.zeros_like(history),torch.zeros_like(links)
        clock = step.float()[:,None,None].log1p().expand(-1,role.size(1),1)
        query = self.read(torch.cat((self.embed(role),meta,clock,links.log1p()),-1))
        observed = self.state(self.embed(history).flatten(1)).unsqueeze(1)
        active = query+observed
        return self.compare(torch.cat((active,query*observed,query),-1))

    @staticmethod
    def objective(logits,valid,labels):
        hits = labels[:,:,1]>0
        binary = F.binary_cross_entropy_with_logits(logits,labels,reduction='none').sum(-1)
        scores = logits[:,:,1].masked_fill(~valid,-1e9)
        marginal = torch.logsumexp(scores,1)-torch.logsumexp(scores.masked_fill(~hits,-1e9),1)
        choice = (hits.any(1) & (valid.sum(1)>1))
        return (binary*valid).sum()/valid.sum().clamp_min(1)+(marginal*choice).sum()/choice.sum().clamp_min(1)

    @staticmethod
    def pick(logits,valid):
        score = logits[:,:,1].masked_fill(~valid,-torch.inf)
        best,index = score.max(1)
        ok = (valid.sum(1)>1) & ((score==best[:,None]).sum(1)==1)
        return index.masked_fill(~ok,-1)


class Orientation:
    """CPU inspector before the first operation. A coordinate is only a hypothesis."""
    def __init__(self,schema,destination_path,disclosure_path):
        from .open_catalog import Catalog
        from .catalog_model import CatalogModel
        self.catalog = Catalog(schema)
        self.destinations = CatalogModel.load(destination_path)
        self.disclosure = Disclosure().eval()
        with np.load(disclosure_path,allow_pickle=False) as pkg:
            self.disclosure.load_state_dict({k:torch.from_numpy(v) for k,v in pkg.items()})
        self.ids,self.desc,self.info,self.tokens = roles(schema,self.catalog.methods)

    @torch.inference_mode()
    def locate(self,sops):
        """Accept alternating user/system readings ending with the current user, before any call."""
        if len(sops)%2!=1:
            raise ValueError('a prefix must end on the user turn')
        points,hits = zip(*(self.catalog.encode(sop) for sop in sops))
        pts = np.vstack([np.zeros(2*WIDTH,np.float32),*points])
        counts = np.stack([self.catalog.empty,*hits]).astype(np.float16)
        series = np.array([[i,i+1,0] for i in range(0,len(sops),2)],np.int64)
        data = [torch.from_numpy(x) for x in (series[None],pts,counts,self.catalog.desc,self.catalog.frames)]
        rank,when = self.destinations(*data)
        choice,ready = self.destinations.choose(rank[:,-1],when[:,-1])
        method = choice.item()
        if method<0:
            return None,False,None
        c = self.catalog.methods[method]
        if ready.item() or len(c.required)<2:
            return c.name,ready.item(),None
        ids = self.ids[method]
        state = np.stack((pts[-1],pts[1:-1:2].sum(0),pts[0::2].sum(0)))
        state /= np.linalg.norm(state,axis=-1,keepdims=True).clip(min=1.)
        links = np.array(overlaps(sops,ids,self.tokens),np.float32)
        features = [self.desc[ids],self.info[ids],np.asarray(len(series)-1),state,links]
        scores = self.disclosure(*(torch.from_numpy(x[None]) for x in features),context=True)
        index = self.disclosure.pick(scores,torch.from_numpy(ids[None]>0)).item()
        return c.name,False,c.required[index] if index>=0 else None
