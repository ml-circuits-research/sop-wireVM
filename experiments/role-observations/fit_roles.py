"""Isolated experiment. Defaults to CPU validation. Only the guarded pworker job fits."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import json
import os
import subprocess
import sys

import numpy as np
import torch
from safetensors.torch import load_file

from fit import Fit, SMALL, checksum, durable, require_fit_checks, save, signature_for
from prepare_roles import HERE, REF, EDITION, NODE, OUT, sha
from role_data import check, load_inputs, read, references
from role_parity import BANK, PIN, SEED, compare, fresh, publish
from sample import sample
from score_roles import BASE, CONTROL, align, candidate, control, dev_jobs, header, run_jobs, validate

DESTINATION=OUT/'twice-731'
CHECKPOINT_FILES=dict(weights='weights.safetensors',optimizer='optimizer.pt',archive='model.zip')


def signature(mode,data):
    native=signature_for('twice',SEED)
    root,source=control(mode)
    assert read(root.parent/'selected.json')['spec']==native
    assert data.variant=='twice' and data.encoding=='linked'
    included=[HERE/k for k in ('fit_roles.py','role_parity.py','score_roles.py',
      'evaluate-roles.mjs','training-input.json','control-roles.json','role-job.sh')]
    included+=[HERE.parent/k for k in ('compare/content.mjs','compare/extend.py','compare/domains.py',
        'editor/distribute.py','api-diagnostic/runtime.mjs','references/parity.mjs','references/measure.py')]
    return dict(control=native,parent=CONTROL[mode],arm='roles',mode=mode,roles=data.roles,
                input=PIN,dataset=EDITION['dataset'],source_roles=source['roles'],
                implementation={str(p.relative_to(HERE.parents[1])):sha(p) for p in included})


def valid_record(record,folder,initial,spec,epoch,orders):
    assert record['epoch']==epoch and record['initial']==initial and record['spec']==spec
    assert record['model']==spec['mode'] and record['variant']=='twice'
    assert record['turns']==904035 and record['updates']==epoch*((904035+255)//256)
    if epoch<=len(orders):
        assert record['order']==orders[epoch-1]
    for key,name in CHECKPOINT_FILES.items():
        check(folder/name,record[key])
    h=header(folder/'model.zip')
    assert h['dataset']==spec['dataset'] and h['mode']==spec['mode'] and h['roles']==spec['roles']


def restore(net,opt,folder,record):
    net.load_state_dict(load_file(folder/'weights.safetensors'))
    opt.load_state_dict(torch.load(folder/'optimizer.pt',map_location='cpu',weights_only=True))
    assert len(opt.state)==len(list(net.parameters()))
    assert all(int(s['step'])==record['updates'] for s in opt.state.values())
    assert opt.param_groups[0]['lr']==record['lr']


class RoleFit(Fit):
    """Same training loop, loss, sampling and selection as twice. Own files and dev worker."""
    def __init__(self,mode,data):
        self.name='roles-twice-'+mode
        self.mode,self.data=mode,data
        self.spec=signature(mode,data)
        self.root=DESTINATION/self.name
        self.root.mkdir(parents=True,exist_ok=True)
        torch.manual_seed(SEED)
        self.net=fresh(mode,data).cuda()
        self.init=checksum(self.net)
        self.lr=.0016 if mode=='toolVSS' else .0008
        self.opt=torch.optim.AdamW(self.net.parameters(),lr=self.lr,weight_decay=.01,fused=True)
        self.steps,self.pending,self.done=0,None,False
        self.rows,self.curve=[],[]

    def submit(self,pool):
        epoch=len(self.rows)+1
        path=self.root/str(epoch)
        progress=path/'training.json'
        if path.exists():
            # No partial pass is visible. Reject any stale source or incomplete checkpoint.
            record=read(progress)
            valid_record(record,path,self.init,self.spec,epoch,self.data.manifest['orders'])
            restore(self.net,self.opt,path,record)
            self.steps=record['updates']
        else:
            with TemporaryDirectory(prefix='.preparing-',dir=self.root) as temp:
                folder=Path(temp)
                record=super().pass_once(epoch,folder)
                stable=folder/'verified'
                stable.mkdir()
                durable(stable/'model.zip',lambda p:publish(folder/'model.zip',p,self.mode,self.data))
                record['archive']=sha(stable/'model.zip')
                for key in ('weights','optimizer'):
                    f=CHECKPOINT_FILES[key]
                    (folder/f).rename(stable/f)
                valid_record(record,stable,self.init,self.spec,epoch,self.data.manifest['orders'])
                durable(stable/'training.json',lambda p:save(p,record))
                stable.rename(path)
        self.rows.append(record)
        self.pending=pool.submit(validate,record,path)


def compare_control(spec,groups):
    # Compare the three shared columns. Only strict effect drives selection.
    cmd=[*NODE,str(REF/'runner.mjs'),str(BASE),json.dumps(spec)]
    result=json.loads(subprocess.check_output(cmd,input=json.dumps(
        dict(panel=False,groups=groups)).encode()+b'\n'))
    [(_,values)]=run_jobs(spec,[groups],1)
    turns=0
    for rows,gold in zip(values,result,strict=True):
        for triple,r in zip(rows,gold,strict=True):
            social=len(r['gold_calls'])==1 and r['gold_calls'][0]['type']=='tool.dialog-reply'
            assert triple==[r['ok'],social,r['content']]
            turns+=1
    return turns


def parity(data,mode,gpu=False):
    root,source=control(mode)
    spec=signature(mode,data)
    net=fresh(mode,data)
    initial=checksum(net)
    if gpu:
        net.cuda()
        # Native GPU batch uses the verified data. Raw fixture metadata
        # is used only for indexing, never to choose a score or adjust logits.
        with np.load(BANK/'wire.npz',allow_pickle=False) as arrays:
            raw={k:arrays[k] for k in ('sizes','wire','lens','dev','gold','types','role_span')}
    else:
        raw=data.raw
    with TemporaryDirectory(prefix='roles-parity-') as temp:
        folder=Path(temp)
        result=compare(net,data,folder,raw,gpu)
        path=folder/'model.zip'
        record=dict(archive=sha(path),model=mode,spec=spec,variant='twice')
        if not gpu:
            groups=list(sample())
            result['control_turns']=compare_control(source,groups)
            assert result['control_turns']==sum(map(len,groups))
            trial=candidate(path,record,'train')
            [(_,values)]=run_jobs(trial,[groups],1)
            result['arm_turns']=sum(map(len,values))
            assert result['arm_turns']==result['control_turns']
            assert data.manifest['orders']==read(root.parent/'selected.json')['orders']
            # Check exact population without evaluating development on random weights.
            aligned=list(align(root,((g,None) for g in dev_jobs())))
            result['aligned']=len(aligned)
            assert result['aligned']==20604
            assert sum(x['control'] for x in aligned)==read(root/'development.json')['groups']['all']['success']
        return dict(**result,mode=mode,initial=initial,roles=len(data.roles),
                    input=PIN,device='cuda' if gpu else 'cpu',archive=record['archive'])


def preflight():
    t=monotonic()
    assert not torch.cuda.is_initialized()
    require_fit_checks()
    data=load_inputs(BANK,PIN)
    data.encoding,data.variant='linked','twice'
    for mode in SMALL:
        result=parity(data,mode)
        print('wirevm CPU parity',json.dumps(result),round(monotonic()-t,1),flush=True)
    assert not torch.cuda.is_initialized()


def train():
    # Same enforced host guards as the native reference job, checked before
    # creating any CUDA context. No unguarded path in the command line.
    jobs=Path(os.environ.get('SOP_GPU_JOBS','/tmp/soplang-gpu-jobs'))
    if (Path('/proc/self/oom_score_adj').read_text().strip()!='1000' or
            not os.environ.get('PYTORCH_CUDA_ALLOC_CONF') or
            not (jobs/str(os.getppid())).is_file() or not (jobs/str(os.getppid())).stat().st_size):
        raise RuntimeError('Expected an exclusive registered pworker job')
    require_fit_checks()
    data=references(BANK,PIN)
    checks=[]
    for mode in SMALL:
        checks.append(parity(data,mode,gpu=True))
        print('wirevm GPU parity',checks[-1],flush=True)
    fits=[RoleFit(mode,data) for mode in SMALL]
    assert all(f.init==c['initial'] for f,c in zip(fits,checks,strict=True))
    assert all(f.spec['input']==PIN for f in fits)
    save(DESTINATION/'parity.json',checks)
    with ThreadPoolExecutor(1) as pool:
        while not all(f.done for f in fits):
            for f in fits:
                if f.done:
                    continue
                if f.pending:
                    f.collect()
                if not f.done:
                    f.submit(pool)
    for left,right in zip(*(f.summary['orders'] for f in fits)):
        assert left==right
    completed=[]
    for f in fits:
        assert f.spec==signature(f.mode,data)
        best=f.root/str(f.summary['selected'])
        development=read(best/'development.json')
        assert development['archive']==f.summary['archive']
        completed.append(dict(selection=f.summary,development=development))
    save(DESTINATION/'completed.json',completed)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    if sys.argv[1:]==['--pworker']:
        train()
    elif sys.argv[1:] in ([],['--preflight']):
        preflight()
    else:
        raise SystemExit('Select --preflight or use the pworker job')
