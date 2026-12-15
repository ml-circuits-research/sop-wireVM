"""Causal composition of the deployed research weights. No external calls."""
import numpy as np
import torch
from .open_catalog import Catalog


class PathPolicy:
    def __init__(self,schema,catalog_model,dialogue):
        self.catalog = Catalog(schema)
        self.destination = catalog_model
        self.dialogue = dialogue

    @torch.inference_mode()
    def global_projection(self,prefix,*,recent_destination=False,recent_binding=False):
        """Scope the two projections independently, preserving the service exclusion."""
        last = next((i for i in reversed(range(len(prefix))) if prefix[i][2]),None)
        active = prefix[last][2][0][0] if last is not None else None
        recent = prefix[last+1:] if last is not None else prefix
        c = self.nominate(recent if recent_destination else prefix)
        if c is None or c.service==active:
            return None
        return self.dialogue.interpreter.bind(recent if recent_binding else prefix,c)

    @torch.inference_mode()
    def catalog_scores(self,prefix):
        rank,when = self.catalog_ratings(prefix)
        return rank,(rank.softmax(-1)*when.sigmoid()).sum(-1)

    @torch.inference_mode()
    def catalog_ratings(self,prefix):
        """Build coordinates on demand from this history, including earlier proposals."""
        seen = 0
        points = [np.zeros(self.catalog.desc.shape[1],np.float32)]
        matches = [self.catalog.empty]
        series = []
        for i,(_,sop,call) in enumerate(prefix):
            vector,overlap = self.catalog.encode(sop)
            points.append(vector)
            matches.append(overlap)
            if call:
                seen = self.catalog.indices[call[0]]+1
            if i%2==0:
                series.append((i,i+1,seen))
        rank,when = self.destination.ratings(torch.tensor([series]),torch.from_numpy(np.stack(points)),
                         torch.from_numpy(np.asarray(matches,dtype=np.float16)),
                         torch.from_numpy(self.catalog.desc),torch.from_numpy(self.catalog.frames))
        return rank[:,-1],when[:,-1]

    @torch.inference_mode()
    def nominate(self,prefix):
        action,now = self.destination.choose(*self.catalog_scores(prefix))
        if not bool(now):
            return None
        return self.catalog.methods[int(action)]

    def global_choice(self,prefix):
        p = self.global_projection(prefix)
        return (p.contract.name,p.values) if p and p.complete else None

    def choose(self,prefix):
        """Return the pair while both policies are on the same path."""
        if not any(call for _,_,call in prefix):
            proposal = self.global_choice(prefix)
            return proposal,proposal
        local = self.dialogue.propose(prefix)
        p = local.projection
        if p.movement==1:
            proposal = self.global_choice(prefix)
            return proposal,proposal
        current = (p.contract.name,p.values) if p.complete else None
        joint = (p.contract.name,local.values) if local.complete else None
        return current,joint
