"""Opt-in read proposals for trajectories with system speech hidden."""
from dataclasses import dataclass

import torch

from .joint_transition import TransitionScorer, transitions
from .shared_names import SharedNames


def select_read(options, scores):
    """One unit of benefit for an exact read, one of cost for a wrong one."""
    if scores.ndim!=1 or len(scores)!=len(options.decisions)+2:
        raise ValueError('invalid scores')
    if not torch.isfinite(scores[:2]).all() or torch.isnan(scores).any() or torch.isposinf(scores).any():
        return None
    best = int(TransitionScorer.choose(scores[None]).item())
    if best<2:
        return None
    decision = options.decisions[best-2]
    if decision.projection.contract.transactional or not decision.complete:
        return None
    probabilities = scores.softmax(0)
    if 2*probabilities[best]-1<=probabilities[0]:
        return None
    return decision


@dataclass
class ReadPolicy:
    """An observation-only selector. It has no facility for executing calls."""
    parent: object
    scorer: TransitionScorer
    names: SharedNames
    read: object

    @torch.inference_mode()
    def propose(self,prefix):
        if any(text or syntax for text,syntax,_ in prefix[1::2]):
            raise ValueError('the read policy expects only earned operations and results between messages')
        edits = self.names.episode(prefix)
        view = self.names.alternate(prefix,edits,self.read)
        menu = transitions(self.parent,prefix,binding_view=view)
        x = torch.from_numpy(menu.features)[None]
        scores = self.scorer(x,torch.ones(x.shape[:2],dtype=torch.bool))[0]
        return select_read(menu,scores)
