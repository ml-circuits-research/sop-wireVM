"""Public incidence between current actions, possible destination methods and requested fields."""
from dataclasses import dataclass

import numpy as np
import torch

from .intervention import Kind


@dataclass(frozen=True)
class Frame:
    methods: tuple
    fields: tuple
    method_features: np.ndarray
    singles: np.ndarray
    compatible: np.ndarray
    requested: np.ndarray


def frame(options, menu, own):
    """Addresses identify edges only. All learned inputs are local descriptors."""
    contracts = [d.projection.contract for d in options.decisions]
    roles = [set(c.required+c.optional) for c in contracts]
    methods = tuple(c.name for c in contracts)
    if len(set(methods))!=len(methods):
        raise ValueError('duplicate method')
    fields, singles = {}, []
    for i,a in enumerate(menu.choices):
        if a.kind==Kind.REQUEST and len(a.fields)==1:
            fields[a.service,a.fields[0]] = len(singles)
            singles.append(i)
    if len(fields)!=len(singles):
        raise ValueError('duplicate question')
    edges = np.zeros((len(menu.choices), len(methods)), bool)
    targets = np.zeros((len(menu.choices), len(fields)), bool)
    for i,a in enumerate(menu.choices):
        if a.kind==Kind.STOP:
            continue
        if a.kind==Kind.REQUEST:
            for k in a.fields:
                targets[i,fields[a.service,k]] = True
            for j,c in enumerate(contracts):
                edges[i,j] = c.service==a.service and set(a.fields)<=roles[j]
        else:
            edges[i,methods.index((a.service,a.method))] = True
        if not edges[i].any():
            raise ValueError('action without a supporting contract')
    x = np.zeros((1+len(methods),options.features.shape[1]+6),np.float32)
    for j,c in enumerate(contracts):
        past = [a for a in own if a.service==c.service]
        asked = {k for a in past if a.kind==Kind.REQUEST for k in a.fields}
        last = own[-1] if own else None
        x[j+1] = (*options.features[j],j,len(past),len(asked & roles[j]),len(asked - roles[j]),
                  bool(last and last.service==c.service),
                  bool(last and (last.service,last.method)==c.name))
    return Frame(methods,tuple(fields),x,np.asarray(singles,dtype=int),edges,targets)


def coordinates(compatible, requested, destination, forecast):
    """Project a forecast onto actions. Never read a target or condition on a future reply."""
    if compatible.shape!=(len(requested),len(destination)-1) or requested.shape[1]!=len(forecast):
        raise ValueError('one probability per public node')
    n = len(requested)
    if not np.isfinite(destination).all() or not np.isfinite(forecast).all():
        raise ValueError('nonfinite forecast')
    support = compatible.astype(np.float32)*destination[None,1:]
    inside = requested.astype(np.float32)*forecast[None,:]
    outside = (~requested).astype(np.float32)*forecast[None,:]
    return np.column_stack((
        np.full(n,destination[0]),np.full(n,destination[1:].max(initial=0)),
        support.sum(1),support.max(1,initial=0),compatible.sum(1),
        inside.sum(1),outside.sum(1),inside.max(1,initial=0),outside.max(1,initial=0),
        np.where(requested,forecast[None,:],1.).min(1,initial=1),
        requested.sum(1)-inside.sum(1),np.full(n,np.sum(forecast*(1-forecast)))
    )).astype(np.float32)


@torch.inference_mode()
def forecast(model, x, categorical):
    if not len(x):
        return np.empty(0,dtype=np.float32)
    tensor = torch.from_numpy(x).unsqueeze(0)
    score,_ = model(tensor,torch.ones(tensor.shape[:2],dtype=torch.bool))
    return (score[0].softmax(-1) if categorical else score[0].sigmoid()).numpy()


@torch.inference_mode()
def propose(menu, public, predictors, policies):
    """Recompute the unresolved information after every observation."""
    method, immediate, remaining = predictors
    destination = forecast(method, public.method_features, True)
    current = menu.features[public.singles]
    soon = forecast(immediate,current,False)
    later = forecast(remaining,current,False)
    def extend(field):
        z = coordinates(public.compatible,public.requested,destination,field)
        return np.column_stack((menu.features,z))
    x = extend(soon)
    views = (menu.features,x,extend(later),x)
    choices = []
    for model,features in zip(policies,views,strict=True):
        inp = torch.from_numpy(features).unsqueeze(0)
        scores,_ = model(inp,torch.ones(inp.shape[:2],dtype=torch.bool))
        best = torch.where(scores[0]==scores[0].max())[0]
        choices.append(int(best[0]) if len(best)==1 else 0)
    return choices,destination,soon,later
