"""Local choices at the start of a service episode. No access to the responding process."""
from dataclasses import dataclass
import numpy as np
import torch

from .destinations import terms
from .discourse import surface
from .joint_transition import transitions


@dataclass(frozen=True)
class Action:
    method: tuple
    role: str = ''
    arguments: object = None
    transactional: bool = False


@dataclass(frozen=True)
class Position:
    choices: tuple
    features: np.ndarray
    bindings: dict
    prior: int


def other_change(before, question, after):
    """Observable from two local menus and the actual request alone."""
    method, role = question.method, question.role
    if method not in after.bindings:
        return True
    a, b = before.bindings[method], after.bindings[method]
    return any(k != role and a.get(k) != b.get(k) for k in a.keys() | b.keys())


class LocalView:
    """Only the latest public observations and the agent's own structured requests."""

    def __init__(self, schema, policy, prior):
        self.policy, self.prior = policy, prior
        self.fields = {}
        for s in schema:
            for field in s['slots']:
                name = field['name']
                self.fields[s['service_name'],name] = (
                    set(surface(name.replace('_',' '))), set(surface(field['description'])),
                    tuple(set(surface(v)) for v in field['possible_values']), field['is_categorical'])

    def observe(self, messages, requests):
        if len(messages) != len(requests)+1 or any(not a.role for a in requests):
            raise ValueError('each reply needs its own question')
        history, words = [], []
        for i,(text,sop) in enumerate(messages):
            if i:
                history.append(('',None,None))
            history.append((text,sop,None))
            words.append(set(terms(sop)[0]))
        options = transitions(self.policy,history)
        prior = self.prior.pick(options)
        actions = [None]
        rows = []
        bindings = {}
        called = 0
        last, earlier = words[-1], set().union(*words[:-1])
        for j,d in enumerate(options.decisions):
            c = d.projection.contract
            vals = d.values
            bindings[c.name] = vals
            asked = {a.role for a in requests if a.method == c.name}
            missing = set(c.required).difference(vals)
            common = (*options.features[j], j, len(asked), len(missing),
                      len(asked & vals.keys()), len(asked & missing),
                      bool(requests and requests[-1].method == c.name),
                      len(last), len(earlier), len(last-earlier))
            if d.complete:
                if j+2 == prior:
                    called = len(actions)
                actions.append(Action(c.name, arguments=vals, transactional=c.transactional))
                rows.append((common, ()))
            fields = c.required+c.optional
            for idx,k in enumerate(fields):
                if k in asked:
                    continue
                name, desc, categories, categorical = self.fields[c.service,k]
                cells = d.projection.grid.get(k, ())
                links = [x for cell in cells for x in cell.typed]
                quotes = [x for cell in cells for x in cell.quotes]
                recent = len(history)-1
                role = (1, k in c.required, k in vals, k in d.extra, idx, len(fields),
                        categorical, len(categories), len(name), len(desc), len(cells),
                        len(links), len(quotes), sum(x.step == recent for x in links),
                        sum(x[1] == recent for x in quotes),
                        len(name & last), len(name & earlier), len(desc & last), len(desc & earlier),
                        sum(bool(v) and v <= last for v in categories),
                        sum(bool(v) and v <= earlier for v in categories))
                rows.append((common, role))
                actions.append(Action(c.name,k))
        if not rows:
            raise ValueError('missing contract')
        features = np.zeros((len(actions),len(rows[0][0])+21),np.float32)
        for i,(common,role) in enumerate(rows,1):
            features[i,:len(common)] = common
            if role:
                features[i,len(common):] = role
        assert prior < 2 or called
        return Position(tuple(actions),features,bindings,called)




class Acquisition(torch.nn.Module):
    """Score each available action and predict changes outside the requested role."""

    def __init__(self, width):
        super().__init__()
        nn = torch.nn
        self.register_buffer('center',torch.zeros(width))
        self.register_buffer('scale',torch.ones(width))
        self.project = nn.Sequential(nn.Linear(width,64),nn.SiLU(),nn.Linear(64,64),nn.SiLU())
        self.head = nn.Sequential(nn.Linear(192,64),nn.SiLU(),nn.Linear(64,2))

    def prepare(self,x):
        z = x.asinh()
        self.center.copy_(z.mean(0))
        self.scale.copy_(z.std(0,correction=0).clamp_min(.001))

    def forward(self,x,mask):
        z = self.project((x.asinh()-self.center)/self.scale)
        mean = (z*mask.unsqueeze(-1)).sum(1)/mask.sum(1,keepdim=True).clamp_min(1)
        peak = z.masked_fill(~mask.unsqueeze(-1),-torch.inf).amax(1)
        context = torch.cat((mean,peak),-1)
        y = self.head(torch.cat((z,context[:,None].expand(-1,z.shape[1],-1)),-1))
        return y[:,:,0].masked_fill(~mask,-torch.inf),y[:,:,1]

    @torch.inference_mode()
    def decide(self,position):
        x = torch.from_numpy(position.features).unsqueeze(0)
        logits,forecast = self(x,torch.ones(x.shape[:2],dtype=torch.bool))
        return logits[0].numpy(),forecast[0].sigmoid().numpy()

    def save(self,path):
        np.savez_compressed(path,**{k:v.cpu().numpy() for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as a:
            model = cls(len(a['center']))
            model.load_state_dict({k:torch.from_numpy(a[k]) for k in a.files})
        return model.eval()
