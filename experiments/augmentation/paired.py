"""Change only the examples at preselected positions of a full continuation pass."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import os
import time

import numpy as np
import torch
from safetensors.torch import load_file, save_file

from bank import AugmentationBank, References, require
from freeze import training_source
from fit import Fit, ROOT, durable, rate, signature_for, save, pack, validate
from train import SMALL, checksum, require_fit_checks, source, sha, loss

HERE = Path(__file__).resolve().parent
SEED = 731


def assignments(groups, n, modules, seed):
    # Reuse the average exposure of the existing four training supplements.
    aux = [x for k, x in modules.items() if k != 'common']
    exposure = sum(round(m*w) for m, _, w in aux) / sum(m for m, _, _ in aux)
    count = round(n*exposure)
    require(n > 0 and n <= count <= sum(map(len, groups)), 'Invalid exposure')
    rng = np.random.default_rng(seed)
    # Random distinct slots, fixed before choosing an arm. Same number of
    # replacement examples and same microbatch boundaries even in control.
    slots = np.sort(rng.choice(sum(map(len,groups)), count, replace=False))
    ids = np.concatenate([rng.permutation(n) for _ in range((count+n-1)//n)])[:count]
    start = cursor = 0
    for group in groups:
        end = start + len(group)
        stop = np.searchsorted(slots,end)
        mask = np.zeros(len(group),dtype=bool)
        mask[slots[cursor:stop]-start] = True
        yield group[~mask], group[mask], ids[cursor:stop]
        start, cursor = end, stop
    require(cursor == count, 'Missing replacement slots')


def checkpoint(path, report, net, opt):
    for name,key in (('weights.safetensors','weights'),('optimizer.pt','optimizer'),('model.zip','archive')):
        require(sha(path/name) == report[key], 'Mismatched ' + name)
    net.load_state_dict(load_file(path/'weights.safetensors'))
    opt.load_state_dict(torch.load(path/'optimizer.pt', map_location='cpu', weights_only=True))
    require(len(opt.state)>0 and all(int(x['step']) == report['updates'] for x in opt.state.values()),
            'Incomplete optimizer restoration')


def update(net, opt, pieces):
    opt.zero_grad(set_to_none=True)
    counts = [int(data.actions[idx].sum()) for data,idx in pieces]
    require(sum(counts)>0,'Missing decisions')
    total = 0
    for (data,idx),count in zip(pieces,counts,strict=True):
        value,_,n = loss(net,data.batch(idx))
        require(count == n,'Decision weight mismatch')
        (value*(n/sum(counts))).backward()
        total = total + value.detach()*n
    if hasattr(net,'messages'):
        # Browser uses a neutral vector for roles absent from the frozen vocabulary.
        net.messages.weight.grad[:2].zero_()
    torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
    opt.step()
    return total, sum(counts)


class Continuation:
    def __init__(self, base, extra, mode, arm, out, modules):
        variant = base.variant
        parent = ROOT/f'seed-{SEED}'/f'{variant}-{mode}'
        chosen = json.loads((parent/'selected.json').read_text())
        spec = signature_for(variant, SEED)
        require(chosen['spec']==spec, 'Original comparison changed')
        self.epoch = chosen['selected']
        start = parent / str(self.epoch)
        original = json.loads((start/'training.json').read_text())
        require(original['archive']==chosen['archive'] and original['weights']==chosen['weights']
                and original['spec']==spec and original['model']==mode, 'Wrong starting model')
        model = Fit(mode,variant,SEED,base)
        self.mode,self.net,self.opt,self.lr = mode,model.net,model.opt,model.lr
        checkpoint(start,original,self.net,self.opt)
        self.initial = checksum(self.net)
        self.modules,self.base,self.extra,self.arm = modules,base,extra,arm
        self.folder=out/mode/arm
        self.spec=dict(base=spec,weights=chosen['weights'],optimizer=original['optimizer'],arm=arm,
                       data=extra.metadata,code=sha(Path(__file__)))
        self.steps=original['updates']
        self.name=mode+'-'+arm
        self.best=dict(epoch=self.epoch,archive=chosen['archive'],score=chosen['curve'][self.epoch-1])
        self.rows=[dict(self.best)]
        self.active=True
        self.pending=None

    def advance(self,pool):
        self.epoch += 1
        path=self.folder/str(self.epoch)
        path.mkdir(parents=True,exist_ok=True)
        progress=path/'training.json'
        if progress.exists():
            r=json.loads(progress.read_text())
            require(r['spec']==self.spec and r['initial']==self.initial and r['epoch']==self.epoch,
                    'Refusing to mix runs')
            checkpoint(path,r,self.net,self.opt)
            self.steps=r['updates']
        else:
            r=self.fit(path)
            durable(progress,lambda p:save(p,r))
        self.pending=pool.submit(validate,r,path)
        self.record=r

    def fit(self,path):
        begin=time.monotonic()
        groups=self.base.order(False,self.epoch-1)
        require(self.steps==(self.epoch-1)*len(groups),'Unexpected parent step count')
        order=sha256()
        objective=torch.zeros((),device='cuda')
        n=turns=replaced=0
        self.net.train()
        print('training',self.name,self.epoch,'start',self.steps,flush=True)
        for i,(common,control,sim) in enumerate(assignments(groups,len(self.extra.train),self.modules,
                                                           SEED+self.epoch),1):
            for part in common,control,sim:
                order.update(len(part).to_bytes(4,'little'))
                order.update(part.astype('<i4').tobytes())
            slices=[(self.base,common)] if len(common) else []
            if len(control):
                slices.append((self.base,control) if self.arm=='original' else (self.extra,sim))
            self.steps+=1
            self.opt.param_groups[0]['lr']=self.lr*rate(self.steps,len(groups))
            delta,decisions=update(self.net,self.opt,slices)
            objective+=delta
            n+=decisions
            turns+=len(common)+len(control)
            replaced+=len(control)
            if i%500==0: print('training',self.name,self.epoch,i,round(time.monotonic()-begin,1),flush=True)
        require(turns==sum(round(m*w) for m,_,w in self.modules.values()),'Wrong training volume')
        if hasattr(self.net,'messages'):
            require(not self.net.messages.weight[:2].count_nonzero().item(),'Unknown role no longer neutral')
        durable(path/'weights.safetensors',lambda p:save_file(self.net.state_dict(),str(p)))
        durable(path/'optimizer.pt',lambda p:torch.save(self.opt.state_dict(),p))
        durable(path/'model.zip',lambda p:pack(self.net,self.base,p))
        result=dict(model=self.mode,variant=self.base.variant,epoch=self.epoch,initial=self.initial,
                    spec=self.spec,updates=self.steps,turns=turns,replacement_slots=replaced,
                    decisions=n,order=order.hexdigest(),loss=objective.item()/n,seconds=time.monotonic()-begin,
                    weights=sha(path/'weights.safetensors'),optimizer=sha(path/'optimizer.pt'),archive=sha(path/'model.zip'))
        print('trained',self.name,self.epoch,turns,replaced,flush=True)
        return result

    def collect(self):
        groups=self.pending.result()['groups']
        self.pending=None
        score=groups['all']['success']
        row=dict(epoch=self.epoch,archive=self.record['archive'],order=self.record['order'],
                 score=score,draw=groups['draw']['success'],dialog=groups['dialog']['success'])
        self.rows.append(row)
        if score>self.best['score']:
            self.best=row
        else:
            self.active=False
        self.summary=dict(model=self.mode,arm=self.arm,best=self.best,curve=self.rows,spec=self.spec)
        save(self.folder/'progress.json',self.summary)


def run():
    require_fit_checks()
    folder=ROOT/'augmentation'/os.environ['SIMULATION_EDITION']
    config=json.loads((folder/'inputs.json').read_text())
    for k in ('groups.jsonl','report.json'):
        require(config[k]==sha(folder/k),'Input digest mismatch')
    require(config.get('training_sources') and list(config['training_sources'])==config['modules'],
            'Rebuild the input manifest with explicit training sources')
    for info in config['training_sources'].values():
        training_source(info)
    variant=config['variant']
    require(variant=='twice','Expected the registered two-pass design')
    base=References(variant)
    extra=AugmentationBank(base,folder/'groups.jsonl',folder/'report.json')
    require(extra.metadata==config['encoder'],'Encoder metadata changed')
    modules=source('typed')[0]['modules']
    fits=[Continuation(base,extra,mode,arm,folder,modules)
          for arm in ('original','simulated') for mode in SMALL]
    with ThreadPoolExecutor(1) as pool:
        while any(f.active for f in fits):
            for f in fits:
                if not f.active:continue
                if f.pending:f.collect()
                if f.active:f.advance(pool)
    for mode in SMALL:
        a,b=[f for f in fits if f.mode==mode]
        require(a.initial==b.initial,'Different initial weights')
        for x,y in zip(a.rows[1:],b.rows[1:]):
            require(x['order']==y['order'], 'Unmatched training schedules')
    save(folder/'completed.json',[f.summary for f in fits])

if __name__=='__main__':
    run()
