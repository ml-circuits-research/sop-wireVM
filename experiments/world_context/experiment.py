"""Matched continuations with explicit treatment of the prior world and of new requests."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import os
import time

import numpy as np
import torch
from safetensors.torch import save_file

from bank import References, cpu_layout, require, recode, bind
from paired import Continuation, update, SEED
from fit import ROOT, durable, save, validate, pack, rate
from train import SMALL, sha, source, require_fit_checks

HERE=Path(__file__).resolve().parent
HOME=ROOT/'world-context'
ARMS=('original','history','combined')


def load(path):
    return json.loads(path.read_bytes())


def read_pilot(name,folder=HOME):
    meta=load(folder/'editor-context-v1'/'edition.json') if name=='pilot' else load(folder/('compound.json' if name=='compound' else 'supplements.json'))
    for f,h in meta.get('code',{}).items():
        require(sha(HERE/f)==h,f'Input builder changed: {f}')
    with np.load(folder/(name+'.npz'),allow_pickle=False) as data:
        d=dict(data)
    expected=meta['pilot' if name=='pilot' else 'arrays']
    require({k:sha256(v.tobytes()).hexdigest() for k,v in d.items()}==expected,'Pilot arrays changed')
    return d,expected


class Bank(References):
    def __init__(self,base,name,folder=HOME):
        d,self.metadata=read_pilot(name,folder)
        self.variant,self.encoding,self.roles='twice','linked',list(base.roles)
        self.menu=base.menu
        self.constants=len(self.menu['public'])
        self.sizes,self.types,self.lens,self.wire,self.gold=[d[k] for k in ('sizes','types','lens','wire','gold')]
        self.actions=np.bincount(self.gold[:,0])
        self.starts=self.lens.cumsum()-self.lens
        self.before=self.actions.cumsum()-self.actions
        require(self.lens.sum()==len(self.wire) and self.lens.max()<=self.menu['positions'] and
                len(self.actions)==len(self.lens) and self.actions.min()>=2 and
                np.array_equal(np.flatnonzero(self.gold[:,2]==0),self.actions.cumsum()-1),'Invalid pilot offsets')
        linked,self.offset,self.edges,unknown=recode(d,self.menu,self.encoding,self.roles)
        self.unknown=unknown
        start=self.sizes.cumsum()-self.sizes
        self.vectors=torch.from_numpy(bind(linked,start)).to(base.vectors.device)
        terms=np.zeros((len(start),int(self.sizes.max())),np.int16)
        for i in range(terms.shape[1]):
            mask=self.sizes>i
            terms[mask,i]=linked[start[mask]+i,2]
        self.terms=torch.from_numpy(terms).to(base.vectors.device)
        if hasattr(base,'types'):
            n=self.constants+1
            width=int(self.sizes[:n].max())
            require(np.array_equal(self.types[:n],base.types[:n]) and np.array_equal(self.sizes[:n],base.sizes[:n])
                and torch.equal(self.vectors[:n],base.vectors[:n]) and torch.equal(self.terms[:n,:width],base.terms[:n,:width]),
                'Original and new catalogue differ')
        self.ids=d.get('ids')
        self.selection=d.get('selection')
        print('wirevm bound',name,len(self.lens),len(self.vectors),'unknown roles',unknown,flush=True)


class Pilot:
    def __init__(self,base,history_dir=HOME):
        self.history=Bank(base,'pilot',history_dir)
        self.extra=Bank(base,'supplement')
        self.selection=self.history.selection
        self.metadata=dict(history=self.history.metadata,combined=self.extra.metadata,
                           unknown=[self.history.unknown,self.extra.unknown],
                           code={f:sha(HERE/f) for f in ('experiment.py','supplements.py')})
        require(np.isin(self.history.ids,self.selection).all() and not base.dev[self.selection].any(),'Pilot outside training')
        self.alternative=np.full(len(base.lens),-1,dtype=np.int32)
        self.alternative[self.history.ids]=np.arange(len(self.history.ids))
        # Fill the extra slots with a without-replacement draw of other original
        # train rows. The two control arms share these exact requests.
        remaining=np.setdiff1d(np.flatnonzero(~base.dev),self.selection)
        controls=np.random.default_rng(SEED).choice(remaining,len(self.extra.lens),replace=False)
        self.extra_index=np.full(len(base.lens),-1,dtype=np.int32)
        self.extra_index[controls]=np.arange(len(controls))
        self.rows=np.concatenate((self.selection,controls))
        require(len(np.unique(self.rows))==len(self.rows) and not base.dev[self.rows].any(),'Duplicate or dev target')
        self.length=base.lens.copy()
        for equivalent,index in [(self.history,self.history.ids),(self.extra,controls)]:
            self.length[index]=np.maximum(self.length[index],equivalent.lens)

    def groups(self,epoch):
        rng=np.random.default_rng(331+epoch)
        ordered=rng.permutation(self.rows)
        ordered=ordered[np.argsort(self.length[ordered]//8,kind='stable')]
        batches=[ordered[i:i+256] for i in range(0,len(ordered),256)]
        rng.shuffle(batches)
        return batches

    def pieces(self,base,batch,arm):
        long=self.alternative[batch]>=0
        new=self.extra_index[batch]>=0
        yield base,batch[~(long|new)]
        if arm=='original':yield base,batch[long]
        else:yield self.history,self.alternative[batch[long]]
        if arm in ('combined','compound'):yield self.extra,self.extra_index[batch[new]]
        else:yield base,batch[new]


class Trial(Continuation):
    def fit(self,path):
        started=time.monotonic()
        batches=self.extra.groups(self.epoch-1)
        denominator=len(self.base.order(False,self.epoch-1))
        start=self.steps
        total=0
        order=sha256()
        self.net.train()
        objective=torch.zeros((),device='cuda')
        for i,group in enumerate(batches,1):
            order.update(group.astype('<i4').tobytes())
            slices=[(bank,ids) for bank,ids in self.extra.pieces(self.base,group,self.arm) if len(ids)]
            require(sum(len(ids) for _,ids in slices)==len(group),'Batch coverage')
            self.steps+=1
            self.opt.param_groups[0]['lr']=self.lr*rate(self.steps,denominator)
            value,decisions=update(self.net,self.opt,slices)
            objective+=value
            total+=decisions
            if i%50==0:print('training',self.name,i,len(batches),round(time.monotonic()-started,1),flush=True)
        require(not self.net.messages.weight[:2].count_nonzero().item(),'Unknown role lost neutrality')
        durable(path/'weights.safetensors',lambda p:save_file(self.net.state_dict(),str(p)))
        durable(path/'optimizer.pt',lambda p:torch.save(self.opt.state_dict(),p))
        durable(path/'model.zip',lambda p:pack(self.net,self.base,p))
        return dict(model=self.mode,variant=self.base.variant,epoch=self.epoch,initial=self.initial,
                    spec=self.spec,updates=self.steps,initial_steps=start,turns=len(self.extra.rows),
                    decisions=total,order=order.hexdigest(),loss=objective.item()/total,seconds=time.monotonic()-started,
                    weights=sha(path/'weights.safetensors'),optimizer=sha(path/'optimizer.pt'),archive=sha(path/'model.zip'))


def run():
    require_fit_checks()
    print('wirevm restoring native model and role table',flush=True)
    base=References('twice')
    info=source('typed')[0]
    require(info['arrays']['wire.npz']==load(HOME/'editor-context-v1'/'edition.json')['base'],'Different replay')
    pilot=Pilot(base)
    fits=[Trial(base,pilot,mode,arm,HOME/'runs',info['modules']) for arm in ARMS for mode in SMALL]
    # One matched slice from exactly the same parent. Dev selection includes the parent.
    with ThreadPoolExecutor(1) as pool:
        for f in fits:
            f.advance(pool)
        for f in fits:
            f.collect()
            print('evaluated',f.name,f.rows[-1]['score'],flush=True)
    for mode in SMALL:
        group=[f for f in fits if f.mode==mode]
        require(len({(f.initial,f.steps,f.rows[-1]['order']) for f in group})==1,'Unmatched treatment')
    durable(HOME/'runs'/'completed.json',lambda p:save(p,[f.summary for f in fits]))


if __name__=='__main__':
    run()
