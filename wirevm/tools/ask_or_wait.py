"""Read consequences of an additional choice from the proposal before any user response."""
from dataclasses import dataclass
import numpy as np

from .discourse import words,surface
from .destinations import terms


@dataclass(frozen=True)
class Effects:
    productive: float
    gain: float
    loss: float
    harm: float

    @property
    def ask(self):
        return self.productive>.5 and self.gain>max(self.loss,self.harm)


def probability(logits):
    x = np.asarray(logits,np.float64)
    w = np.exp(x-x.max())
    return w/w.sum()


def entropy(p):
    return -float(p @ np.log(p.clip(1e-30)))


def profile(policy,prefix,d,menu):
    """The two views share a public schedule. The second also sees the observed prefix."""
    p = d.projection
    c = p.contract
    core = policy.base.policy
    index = core.catalog.indices[c.name]
    interpreter = core.dialogue.interpreter
    k = menu.role
    role = interpreter.roles[c.name]
    public = menu.options[0].source=='public'
    openings = [j for j,(_,_,call) in enumerate(prefix) if call]
    structural = (len(prefix)//2,len(openings),int(not openings),p.movement is not None,
                  c.transactional,len(c.required),len(c.optional),c.required.index(k),k not in role,
                  len(words(k)),len(surface(menu.description)),public,len(menu.options) if public else 0)

    rank,now = core.catalog_scores(prefix)
    scores = probability(rank[0].numpy())
    _,movement = interpreter.movement_scores(prefix)
    local = probability(movement) if movement is not None else None
    direction = 1 if p.movement is None else p.movement
    support = (scores[index],scores.max()-scores[index],entropy(scores),now.item(),
               local[direction] if local is not None else 1.,entropy(local) if local is not None else 0.)
    signals = [set(terms(sop)[0]) for _,sop,_ in prefix]
    labels = words(k)|words(menu.description)
    latest = signals[-1]
    before = signals[-2] if len(signals)>1 else set()
    user = set().union(*signals[::2])
    supplied = {o.value for o in menu.options}
    sizes = [len(surface(v)) for v in supplied]
    view = (len(supplied),min(sizes),max(sizes),sum(o.source=='mention' for o in menu.options),
            sum(o.step==len(prefix)-1 for o in menu.options),len(user),len(latest),
            len(before & labels),len(labels & user),len(labels & latest),len(latest & c.description),
            len(user & c.description),len(before & latest),len(user & before))
    binding = interpreter.binding_scores(p.grid)
    fixed = d.values
    other = []
    for key,cells in p.grid.items():
        pr = probability(binding[key])
        if key==k:
            offered = sum(w for a,w in zip(cells,pr) if a.value in supplied)
            unknown = (len(cells),pr[0],entropy(pr),offered,len(supplied & set(fixed.values())))
            continue
        chosen = fixed.get(key)
        cell = next((cell for cell in cells if cell.value==chosen),None)
        # Newly grounded arguments may have no weight in the unmodified grid.
        chosen_weight = sum(w for a,w in zip(cells,pr) if a.value==chosen)
        typed = cell.typed if cell else ()
        quotes = cell.quotes if cell else ()
        other.append([chosen_weight,entropy(pr),len(cells),len(typed),len(quotes),
                      any(x.act=='@user' for x in typed),any(x.act=='@result' for x in typed),
                      any(x.act=='@call' for x in typed),any(t[1]%2==0 for t in quotes)])
    a = np.asarray(other or [[1.,0.,0.,0.,0.,0.,0.,0.,0.]])
    values = (len(fixed),len(d.extra),len(fixed)-len(set(fixed.values())),
              len(set(c.optional)-fixed.keys()),np.prod(a[:,0]),a[:,0].min(),a[:,1].max(),*a.mean(0))
    return np.asarray(structural,float),np.asarray((*support,*view,*unknown,*values),float)


class Readout:
    def __init__(self,center,scale,coefficients):
        self.center = center
        self.scale = scale
        self.coefficients = coefficients

    def predict(self,x):
        z = (np.arcsinh(x)-self.center)/self.scale
        logits = z@self.coefficients[:-1]+self.coefficients[-1]
        return 1/(1+np.exp(-np.clip(logits,-50,50)))

    def effects(self,views):
        x = np.concatenate(views)[:len(self.center)]
        return Effects(*map(float,self.predict(x)))

    def save(self,path):
        np.savez_compressed(path,center=self.center,scale=self.scale,coefficients=self.coefficients)

    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as m:
            return cls(m['center'],m['scale'],m['coefficients'])

    @classmethod
    def fit(cls,x,y):
        """Four independent convex fits with an unpenalized intercept and one balanced pseudo-row."""
        x = np.arcsinh(np.asarray(x,np.float64))
        y = np.asarray(y,np.float64)
        if not len(x) or y.shape!=(len(x),4) or not np.isfinite(x).all() or not np.isin(y,[0,1]).all():
            raise ValueError('expected observations and four binary targets')
        center = x.mean(0)
        scale = x.std(0)
        scale[scale<1e-8] = 1.
        z = np.vstack(((x-center)/scale,np.zeros(x.shape[1])))
        z = np.column_stack((z,np.ones(len(z))))
        y = np.vstack((y,np.full(4,.5)))
        prior = np.eye(z.shape[1])
        prior[-1,-1] = 0.
        betas = []
        for column in y.T:
            def loss(beta):
                a = z@beta
                return np.logaddexp(0,a).sum()-column@a+.5*(beta[:-1]@beta[:-1])
            beta = np.zeros(z.shape[1])
            for _ in range(80):
                p = 1/(1+np.exp(-np.clip(z@beta,-50,50)))
                h = z.T@((p*(1-p))[:,None]*z)+prior
                g = z.T@(p-column)+prior@beta
                step = np.linalg.solve(h,g)
                if g@step<1.e-10:
                    break
                cost = loss(beta)
                fraction = 1.
                while loss(beta-step*fraction)>cost-.01*fraction*(g@step):
                    fraction *= .5
                    if fraction<1.e-10:
                        raise RuntimeError('readout failed line search')
                beta -= step*fraction
            else:
                raise RuntimeError('readout failed to converge')
            betas.append(beta)
        return cls(center,scale,np.column_stack(betas))
