"""Policies share the native operation and pointer heads. One synchronous graph pass."""
from pathlib import Path
import json
import numpy as np
import torch
from torch import nn
from policies import EditorPolicy,WIDTH
from train import Comparison,arrays,sha,DEST
from recode import BANK,HERE

class References(Comparison):
    def __init__(self,variant):
        self.menu,raw=arrays('typed','wire')
        self.variant=variant
        self.roles=[]
        if variant!='control':
            assert variant in ('separate','linked')
            meta=json.loads((BANK/'verified.json').read_text())
            assert sha(DEST/'typed/wire.npz')==meta['input']
            for name,h in meta['source'].items():assert sha(HERE/name)==h
            def load(name):
                assert sha(BANK/name)==meta['arrays'][name]
                return np.fromfile(BANK/name,dtype='<u4')
            raw['features']=load(variant).reshape(-1,3)
            if variant=='linked':
                self.offset=load('starts').astype(np.int64)
                edge=load('edge').reshape(-1,2)
                self.roles,role=np.unique(edge[:,1],return_inverse=True)
                self.roles=[int(x) for x in self.roles]
                self.edges=np.stack([edge[:,0],role+1],axis=-1).astype(np.int32)
        super().__init__(self.menu,raw)

    def batch(self,idx):
        base=super().batch(idx)
        if self.variant!='linked':return base
        # A separate snapshot for each choose position. Include only the
        # existing prefix. No incoming edges from calls not yet executed.
        encoded,ids,types,batch,t=base
        n=self.actions[idx]
        row=np.repeat(np.arange(len(n)),n)
        y=self.gold[np.repeat(self.before[idx],n)+np.arange(len(row))-np.repeat(n.cumsum()-n,n)]
        count=self.constants+y[:,1]
        width=self.constants+ids.shape[1]
        wires=np.broadcast_to(np.arange(1,width+1),(len(row),width)).copy()
        grid=np.arange(ids.shape[1])
        wires[:,self.constants:]=self.wire[np.where(grid<y[:,1,None],self.starts[idx[row],None]+grid,0)]
        wires[np.arange(width)>=count[:,None]]=0
        start=self.offset[wires]
        lengths=(self.offset[wires+1]-start).reshape(-1)
        ix=np.flatnonzero(lengths)
        length=lengths[ix]
        src=np.repeat(ix,length)
        edge=np.repeat(start.reshape(-1)[ix]-(length.cumsum()-length),length)+np.arange(len(src))
        dest,role=self.edges[edge].T
        if np.any(dest>=count[src//width]):raise ValueError('Reference to a future result')
        dest=dest+src//width*width
        graph=torch.as_tensor(np.stack((src,dest,role)),device='cuda',dtype=torch.long)
        return encoded,(ids,graph),types,batch,t

class LinkedPolicy(EditorPolicy):
    def __init__(self,mode,catalog,roles):
        super().__init__(mode,catalog=catalog)
        # Two diagonal maps per ordered SOP role. An unseen role uses the
        # neutral fallback row. No extra attention or domain vocabulary.
        self.messages=nn.Embedding(2*(len(roles)+1),WIDTH)
        nn.init.normal_(self.messages.weight,std=WIDTH**-.5)
        nn.init.zeros_(self.messages.weight[:2])

    def propagate(self,original,graph):
        src,dest,role=graph
        x=original.flatten(0,1)
        updates=torch.zeros_like(x)
        updates.index_add_(0,src,x[dest]*self.messages(2*role))
        updates.index_add_(0,dest,x[src]*self.messages(2*role+1))
        return (x+updates).view_as(original)

    def forward(self,table,inputs,types,batch,steps,actions=None):
        ids,graph=inputs
        constants=table[1:self.constants+1].expand(len(batch),-1,-1)
        x=self.propagate(torch.cat((constants,table[ids[batch]]),dim=1),graph)
        # Reuse the two native policies with a decision-specific embedding table.
        rep=x[:,self.constants:]
        local=torch.arange(rep.shape[0]*rep.shape[1],device=rep.device).view(rep.shape[:2])
        features,wires=self.represent(rep.flatten(0,1),local)
        rows=torch.arange(len(steps),device=rep.device)
        state=features[rows,steps]
        ops=self.op(state)
        chosen=ops.argmax(-1) if actions is None else actions
        roles=self.role(self.arity*chosen[:,None]+torch.arange(self.arity,device=rep.device))
        q=self.query(torch.cat([state[:,None,:].expand_as(roles),roles],dim=-1))
        keys=self.keys(torch.cat([x[:,:self.constants],wires],dim=1))
        scores=torch.bmm(q,keys.transpose(1,2))/WIDTH**.5
        available=torch.arange(scores.shape[2],device=rep.device)[None,:]<(self.constants+steps[:,None])
        allowed=self.domain[chosen].gather(2,types[batch,None,:].expand(-1,self.arity,-1).long())
        return ops,scores.masked_fill(~(allowed&available[:,None,:]),-1e4)

def make(mode,data):
    if data.variant=='linked':return LinkedPolicy(mode,data.menu,data.roles)
    return EditorPolicy(mode,catalog=data.menu)
