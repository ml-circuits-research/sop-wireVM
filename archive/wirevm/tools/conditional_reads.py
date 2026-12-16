"""Optional research policy on histories with previously earned observations."""
from collections import Counter
import csv
from dataclasses import dataclass
import io

import numpy as np
import torch

from .answer_interpretation import Associations
from .conditional_action import ConditionalAction, current_options, concrete_arms, selected
from .revision_model import RevisionModel
from .shared_names import SharedNames


def load_weights(model,data,prefix):
    weights={k:torch.from_numpy(data[prefix+k]).float() for k in model.state_dict()}
    if not all(torch.isfinite(value).all() for value in weights.values()):
        raise ValueError('invalid weights')
    model.load_state_dict(weights)
    return model.eval()


@dataclass
class ConditionalReads:
    parent: object
    read: object
    names: SharedNames
    table: Associations
    revision: RevisionModel
    boundary: int
    models: tuple

    @classmethod
    def load(cls,archive,parent,read):
        with np.load(archive,allow_pickle=False) as data:
            if int(data['format'])!=1:
                raise ValueError('unknown conditional reads format')
            names=SharedNames.load(data['names'].tobytes())
            def rows(key):
                return csv.DictReader(io.StringIO(data[key].tobytes().decode()))
            entries={tuple(r['phrase'].split()):(r['value'],int(r['hits']),int(r['total']))
                     for r in rows('phrases')}
            uses=Counter({(r['role'],r['value']):int(r['count']) for r in rows('usage')})
            revision=load_weights(RevisionModel(int(data['width'])),data,'revision.')
            nets=tuple(load_weights(ConditionalAction(91,True),data,f'{i}.') for i in range(3))
            return cls(parent,read,names,Associations(entries,uses),revision,int(data['boundary']),nets)

    @torch.inference_mode()
    def propose(self,history):
        pairs,point,features=current_options(self.parent,history,self.names,self.read,
                                             self.table,self.revision,self.boundary)
        mask=torch.ones(features.shape[:2],dtype=torch.bool)
        logs=torch.stack([n.combine(*n(point,features,mask)) for n in self.models])
        scores=torch.logsumexp(logs,0)-np.log(len(self.models))
        if not torch.isfinite(scores[:,:2]).all() or torch.isnan(scores).any():
            return None
        choice=int(concrete_arms(scores,features[...,4].bool())[0,1])
        decision=selected(pairs,choice)
        if decision is None or decision.projection.contract.transactional or not decision.complete:
            return None
        return decision
