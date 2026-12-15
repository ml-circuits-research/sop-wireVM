"""Read an observed prefix using the frozen movement, address and revision networks.

A projection proposes an operation. No method is executed. Previous machine
observations are inputs and must correspond to actual earlier turns.
"""
from collections import Counter
from dataclasses import dataclass
import io
import json
from zipfile import ZipFile

import numpy as np
import torch

from . import discourse as m, trajectory as t, obligations, revisable_state, text_witnesses
from .value_frames import Codec, units
from .role_transfer import ExtendingCodec, UnitVocabulary


@dataclass(frozen=True)
class Projection:
    movement: int
    contract: object = None
    grid: object = None
    selected: object = None
    complete: bool = False

    @property
    def values(self):
        return {k:cell.value for k,cell in (self.selected or {}).items()}


class Interpreter:
    """One frozen CPU interpreter for a public set of operations."""
    def __init__(self,schema,base,revision,address,*,year):
        with ZipFile(base) as archive:
            with np.load(io.BytesIO(archive.read('selector.npz')),allow_pickle=False) as pkg:
                self.selector = t.Trajectory(pkg)
            with np.load(io.BytesIO(archive.read('binder.npz')),allow_pickle=False) as pkg:
                self.binder = m.Forest(pkg,'bind')
                aliases = Counter({(tuple(s),k,v):n for s,k,v,n in json.loads(pkg['aliases'].item())})
        self.lexicon = m.make_lexicon(schema,aliases)
        codec = Codec(units(aliases)[0],m.fields(schema),year)
        self.codec = ExtendingCodec(codec,UnitVocabulary.learn(aliases).extend(schema))
        self.menu = t.coordinates(schema)
        self.roles,questions = text_witnesses.coordinates(schema)
        self.questions = torch.from_numpy(questions)
        self.address = address.eval()
        self.revision = revision.eval()

    def movement_scores(self,prefix,*,anchor=None):
        """A prefix alternates user, system, user. A two-turn suffix may start with a system."""
        if not prefix:
            raise ValueError('missing current message')
        self.selector.reset()
        prior = None
        start = 1-len(prefix)%2
        for j,(_,sop,call) in enumerate(prefix,start):
            if j%2:
                prior = sop
                if call:
                    anchor = tuple(call[0])
            else:
                if call:
                    raise ValueError('an operation cannot be observed on a user turn')
                opts = self.menu[anchor[0]] if anchor else ()
                logits = self.selector.advance(prior,sop,opts,anchor)
        return opts,logits

    def direction(self,prefix,*,anchor=None):
        opts,logits = self.movement_scores(prefix,anchor=anchor)
        if logits is None:
            return None,None
        move = int(logits.argmax())
        return move, opts[move-2] if move>=2 else None

    def project(self,prefix,c):
        return self.project_context(self.context(prefix),c)

    def context(self,prefix):
        """Construct observed evidence once for competing contracts."""
        history = []
        memory = text_witnesses.Memory()
        for j,(text,sop,call) in enumerate(prefix,1-len(prefix)%2):
            memory.add(j,text,sop,j%2)
            history.append(t.event(j,text,sop,self.lexicon,'SYSTEM' if j%2 else 'USER',call,self.codec))
        return m.Position(history,t.vocabulary()),memory

    def project_context(self,context,c):
        state,memory = context
        bindings = list(state.bindings(c))
        scores = self.binder([row for _,row in bindings])
        initial = obligations.inspect(state,c,[0.,0.,1.],scores)
        fixed = {k:link.value for k,link in initial.identified.items()}
        questions = self.spans(memory,c,state.now)
        return revisable_state.project(state,c,fixed,bindings,scores,questions)

    def spans(self,memory,c,now):
        roles = self.roles[c.name]
        if not roles or not memory.length:
            return {}
        width = 32*((memory.length+31)//32)
        x = np.pad(memory.matrix(),((0,width-memory.length),(0,0)))
        tokens = torch.from_numpy(x).unsqueeze(0).expand(len(roles),-1,-1)
        query = self.questions[list(roles.values())]
        scores = self.address(tokens,query,torch.full((len(roles),),now+1,dtype=torch.int32))
        logp = torch.log_softmax(scores,dim=1)
        mass,ids = torch.topk(logp[:,1:],8,dim=1)
        result = {}
        for k,null,weights,indices in zip(roles,logp[:,0].tolist(),mass.tolist(),ids.tolist(),strict=True):
            spans = []
            for p,ix in zip(weights,indices,strict=True):
                if p > -1e8:
                    spans.append([p,*memory.witness(*divmod(ix,width),now)])
            result[k] = null,spans
        return result

    @torch.inference_mode()
    def propose(self,prefix,*,anchor=None):
        """Return source-carrying choices from triples of text, syntax and previous call."""
        move,c = self.direction(prefix,anchor=anchor)
        if c is None:
            return Projection(move)
        return self.bind(prefix,c,move=move)

    @torch.inference_mode()
    def bind(self,prefix,c,*,move=None):
        """Resolve the arguments of a public method using only the supplied observations."""
        grid = self.project(prefix,c)
        selected,complete = revisable_state.decide(c,grid,self.binding_scores(grid),{})
        return Projection(move,c,grid,selected,complete)

    @torch.inference_mode()
    def binding_scores(self,grid):
        """Expose the existing comparison, including each role's empty alternative."""
        logits = {}
        if grid:
            lengths = [len(cells) for cells in grid.values()]
            mask = np.arange(max(lengths))[None,:] < np.asarray(lengths)[:,None]
            rows = np.asarray([a.features for cells in grid.values() for a in cells],np.float32)
            block = np.zeros((*mask.shape,rows.shape[1]),np.float32)
            block[mask] = rows
            scores = self.revision(torch.from_numpy(block[None]),torch.from_numpy(mask[None]))[0].numpy()
            logits = {k:scores[i,:len(cells)] for i,(k,cells) in enumerate(grid.items())}
        return logits
