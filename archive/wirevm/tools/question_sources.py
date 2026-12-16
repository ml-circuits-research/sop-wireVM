"""Condition the assignment of existing candidates on the public questions they follow."""
from dataclasses import replace

import numpy as np
import torch

from .conditional_action import observation,alternatives,concrete_arms,selected
from .intervention import Kind
from .joint_transition import transitions
from .operation_changes import ObservationFrame,assignment_batch,unique_choices


def addresses(space,questions):
    """Append source features without altering a single axis, value, or witness."""
    if any(a.kind!=Kind.REQUEST for a in questions):
        raise ValueError('expected requests')
    if not space.axes:
        return space
    d=space.original
    c=d.projection.contract
    now=2*len(questions)
    relevant={2*j for j,a in enumerate(questions,1) if a.service==c.service}
    rows=[]
    for axis in space.axes:
        key=axis.key
        asked={j for j in relevant if key in questions[j//2-1].fields}
        cells={v.value:v for v in d.projection.grid[key]}
        latest=max(asked,default=-1)
        extra=d.extra.get(key)
        for value,sources in zip(axis.values,axis.sources,strict=True):
            times={s.step for s in sources}
            cell=cells.get(value)
            if cell:
                times.update(t.step for t in cell.typed)
                times.update(v[1] for v in cell.quotes)
            if extra is not None and extra.value==value:
                times.add(getattr(extra,'evidence',extra).step)
            if any(t<0 or t>now or t%2 for t in times):
                raise ValueError('expected user witnesses up to this reply')
            matches=times&asked
            tail=max(times,default=-1)
            rows.append((len(relevant),len(asked),now in asked,len(questions[latest//2-1].fields) if asked else 0,
                         len(times),0 in times,len(matches),len(times&(relevant-asked)),
                         now in matches,latest in times,tail in asked,any(j<latest for j in matches),
                         bool(times and asked and tail<latest),bool(times and asked and tail>latest),
                         len(matches)/max(1,len(times)),
                         sum(1/len(questions[j//2-1].fields) for j in matches),
                         any(len(questions[j//2-1].fields)==1 for j in matches)))
    x=np.concatenate((space.features,np.asarray(rows,np.float32)),axis=1)
    return replace(space,features=x)


def menus(actor,history):
    if any(text or sop or call for text,sop,call in history[1::2]):
        raise ValueError('only the prefix before the first operation is allowed')
    binding=actor.names.alternate(history,actor.names.episode(history),actor.read)
    opts=transitions(actor.parent,history,binding_view=binding)
    frame=ObservationFrame(actor.parent,binding,actor.table)
    return opts,[frame.project(d) for d in opts.decisions]


def ranked_choices(actor,point,features):
    """Expose the winner and the priced read for the same public evidence."""
    x=torch.from_numpy(features)[None]
    mask=torch.ones(x.shape[:2],dtype=torch.bool)
    logs=torch.stack([n.combine(*n(point,x,mask)) for n in actor.models])
    scores=torch.logsumexp(logs,0)-np.log(len(actor.models))
    if not torch.isfinite(scores[:,:2]).all() or torch.isnan(scores).any():
        return 0,0
    return tuple(concrete_arms(scores,x[...,4].bool())[0].tolist())


def choose(actor,point,features,pairs):
    _,priced=ranked_choices(actor,point,features)
    decision=selected(pairs,priced)
    if decision and decision.complete and not decision.projection.contract.transactional:
        return decision.projection.contract.name,decision.values
    return None


def assigned(spaces,nets,boundary,hide_from=None):
    x,mask=assignment_batch(spaces,boundary)
    if x is None:
        return tuple(zip(*(observation(s,s.original,[],[]) for s in spaces)))
    if hide_from is not None:
        x[...,hide_from:]=0
    probs=torch.stack([net(x,mask).softmax(-1) for net in nets]).mean(0)
    if not torch.isfinite(probs).all():
        raise ValueError('invalid probabilities')
    indices=unique_choices(probs).tolist()
    answers=[]
    for space,ix,p in zip(spaces,indices,probs.numpy(),strict=True):
        n=len(space.axes)
        answers.append(observation(space,space.select(ix[:n]),ix[:n],p[:n]))
    return tuple(zip(*answers))


@torch.inference_mode()
def compare(actor,history,questions,control,linked):
    """Evaluate the same observation under aligned, masked and shifted addresses."""
    if not questions or len(history)!=2*len(questions)+1:
        raise ValueError('each user answer needs its own request')
    opts,spaces=menus(actor,history)
    point=torch.from_numpy(actor.parent.base.policy.catalog.encode(history[-1][1])[0])[None]
    normal=[addresses(s,questions) for s in spaces]
    rotated=questions[1:]+questions[:1]
    shifted=[addresses(s,rotated) for s in spaces]
    results=[]
    for pairs,evidence in (alternatives(spaces,actor.revision,actor.boundary),
                           assigned(normal,control,actor.boundary,max(s.features.shape[1] for s in spaces)),
                           assigned(normal,linked,actor.boundary),
                           assigned(shifted,linked,actor.boundary)):
        x=np.concatenate((opts.features,np.asarray(evidence,np.float32)),axis=1)
        action=choose(actor,point,x,pairs)
        results.append((action,{p.revised.projection.contract.name:p.revised.values
                                for p in pairs if p.revised.complete}))
    return results
