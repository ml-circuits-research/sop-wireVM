"""Compare complete transitions using a common view of the observed dialogue."""
from dataclasses import dataclass

import numpy as np
import torch

from .argument_sources import Decision
from .obligations import probabilities
from .projected_turn import Projection
from .revisable_state import decide


@dataclass(frozen=True)
class Options:
    decisions: tuple
    features: np.ndarray
    width: int
    move: int
    serial: int

    def action(self,index):
        """Labels 0 and 1 mean wait and no expressible action, respectively."""
        if index<0 or index>=len(self.decisions)+2:
            raise ValueError('unknown transition')
        if index<2:
            return None
        d = self.decisions[index-2]
        if not d.complete:
            raise ValueError('missing mandatory value')
        return d.projection.contract.name,d.values


def evidence(d,logits,step):
    c = d.projection.contract
    values = d.values
    # Pool the same role descriptors across public schemas with different arities.
    rows = []
    for k,cells in d.projection.grid.items():
        prob = probabilities(logits[k])
        value = values.get(k)
        chosen = next((j for j,x in enumerate(cells) if x.value==value),None)
        cell = cells[chosen] if chosen is not None else None
        links = cell.typed if cell else ()
        quotes = cell.quotes if cell else ()
        steps = [x.step for x in links]+[x[1] for x in quotes]
        if k in d.extra:
            witness = d.extra[k]
            steps.append(getattr(witness,'evidence',witness).step)
        src = {x.act for x in links}
        p = prob[chosen] if cell else 0.
        recent = max(steps,default=-1)
        rows.append((k in c.required,value is not None,k in d.extra,len(cells),p,prob[0],
                     prob.max(),float(-prob@np.log(prob.clip(1.e-30))),
                     len(links),len(quotes),'@user' in src,'@system' in src,
                     '@result' in src,'@call' in src,any(q[1]%2==0 for q in quotes),
                     recent==step,recent==step-1,recent>=0,step-recent))
    a = np.asarray(rows) if rows else np.zeros((1,19))
    return (len(values),len(d.extra),len(values)-len(set(values.values())),
            len(set(c.required)-values.keys()),len(set(c.optional)-values.keys()),
            a[:,4].min(),np.prod(a[:,4]),*a.mean(0),*a.max(0))


def bind(policy,prefix,context,c,move):
    base = policy.base
    dialogue = base.policy.dialogue
    machine = dialogue.interpreter
    grid = machine.project_context(context,c)
    logits = machine.binding_scores(grid)
    chosen,complete = decide(c,grid,logits,{})
    p = Projection(move,c,grid,chosen,complete)
    d = Decision(p,dialogue.sources.fill(prefix,p) if move is not None else {})
    calendar,raw,stable = base.evidence.read(prefix,c,d.values)
    d = Decision(p,d.extra|calendar|(stable if base.filtered else raw))
    if move is None:
        d = Decision(p,d.extra|policy.grounding.read(prefix,c,d.values))
    return d,logits


@torch.inference_mode()
def transitions(policy,prefix,*,binding_view=None):
    """All local actions, plus the three leading external actions before timing or binding."""
    if not prefix or len(prefix)%2!=1 or any(x[2] for x in prefix[::2]):
        raise ValueError('expected prefix ending with current user')
    core = policy.base.policy
    m = core.dialogue.interpreter
    rank,when = core.catalog_ratings(prefix)
    ready = (rank.softmax(-1)*when.sigmoid()).sum(-1)
    best,now = core.destination.choose(rank,ready)
    ranks,times = rank[0].numpy(),when[0].numpy()
    global_p = probabilities(ranks)
    methods = core.catalog.methods
    prev = [(j,r[0]) for j,(_,_,r) in enumerate(prefix) if r]
    active = prev[-1][1] if prev else None
    local,logits = m.movement_scores(prefix) if active else ((),None)
    local_p = probabilities(logits) if active else np.array([0.,1.])
    move = int(logits.argmax()) if active else -1
    external = [j for j in np.argsort(-ranks,kind='stable') if not active or methods[j].service!=active[0]][:3]
    menu = [(core.catalog.indices[c.name],j) for j,c in enumerate(local,2)]
    menu += [(int(j),None) for j in external]
    if not menu:
        raise ValueError('empty operation catalog')
    binding = prefix if binding_view is None else binding_view
    if len(binding)!=len(prefix) or any(a!=b if i%2 else b[2] is not None
                                        for i,(a,b) in enumerate(zip(prefix,binding))):
        raise ValueError('binding view must preserve observed system turns and calls')
    context = m.context(binding)
    serial = 0
    decisions,rows = [],[]
    for i,(a,step) in enumerate(menu):
        c = methods[a]
        d,bindings = bind(policy,binding,context,c,step)
        decisions.append(d)
        prior = (move==step if step is not None else move in (-1,1) and bool(now) and a==int(best))
        if prior and d.complete:
            serial = i+2
        direction = step if step is not None else 1
        route = local_p[direction]
        local_margin = logits[direction]-logits.max() if active else 0.
        structure = (d.complete,bool(active),step is not None,prior,c.transactional,
                     len(c.required),len(c.optional),len(prefix)//2,len(prev),
                     len(prefix)-1-prev[-1][0] if prev else len(prefix),
                     active==c.name,any(k==c.name for _,k in prev),
                     ranks[a],ranks[a]-ranks.max(),global_p[a],global_p.max(),times[a],ready.item(),
                     global_p[a]*ready.item(),local_p[0],local_p[1],route,local_margin,
                     max(local_p),local_p[1]*global_p[a])
        rows.append((*structure,*evidence(d,bindings,len(prefix)-1)))
    return Options(tuple(decisions),np.asarray(rows,np.float32),len(structure),move,serial)


class TransitionScorer(torch.nn.Module):
    """Two global outcomes and one comparable score for each feasible action."""
    def __init__(self,size):
        super().__init__()
        nn = torch.nn
        self.register_buffer('center',torch.zeros(size))
        self.register_buffer('scale',torch.ones(size))
        self.register_buffer('visible',torch.ones(size,dtype=torch.bool))
        self.encoder = nn.Sequential(nn.Linear(size,64),nn.SiLU(),nn.Linear(64,64),nn.SiLU())
        self.global_score = nn.Sequential(nn.Linear(128,64),nn.SiLU(),nn.Linear(64,2))
        self.operation = nn.Sequential(nn.Linear(192,64),nn.SiLU(),nn.Linear(64,1))

    def prepare(self,features,width):
        if not 0<width<=features.shape[1] or not torch.isfinite(features).all():
            raise ValueError('expected finite features and a visible prefix')
        x = features.asinh()
        self.center.copy_(x.mean(0))
        std = x.std(0,correction=0)
        self.scale.copy_(torch.where(std>1.e-5,std,1.))
        self.visible.copy_(torch.arange(len(self.visible))<width)

    def forward(self,features,mask):
        valid = mask & features[:,:,0].bool()
        x = (features.asinh()-self.center)/self.scale
        x = x.masked_fill(~(self.visible & mask.unsqueeze(-1)),0.)
        z = self.encoder(x)
        n = mask.sum(1,keepdim=True).clamp_min(1)
        mean = (z*mask.unsqueeze(-1)).sum(1)/n
        peak = z.masked_fill(~mask.unsqueeze(-1),-torch.inf).amax(1)
        pool = torch.cat((mean,peak),-1)
        h = torch.cat((z,pool[:,None].expand(-1,z.shape[1],-1)),-1)
        each = self.operation(h).squeeze(-1).masked_fill(~valid,-torch.inf)
        return torch.cat((self.global_score(pool),each),1)

    @staticmethod
    def choose(scores):
        best,idx = scores.max(-1)
        tie = (scores==best.unsqueeze(-1)).sum(-1)>1
        return idx.masked_fill(tie,1)

    @torch.inference_mode()
    def pick(self,options):
        x = torch.from_numpy(options.features).unsqueeze(0)
        return int(self.choose(self(x,torch.ones(x.shape[:2],dtype=torch.bool))).item())

    def save(self,path):
        np.savez_compressed(path,**{k:v.cpu().numpy() for k,v in self.state_dict().items()})

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as a:
            model = cls(len(a['center']))
            model.load_state_dict({k:torch.from_numpy(a[k]) for k in a.files})
        return model.eval()


class JointPolicy:
    """Retain source-bearing assignments. An unavailable proposal has no execution rights."""
    def __init__(self,policy,scorer):
        self.policy = policy
        self.scorer = scorer

    def propose(self,prefix):
        opts = transitions(self.policy,prefix)
        idx = self.scorer.pick(opts)
        return opts.decisions[idx-2] if idx>=2 else None
