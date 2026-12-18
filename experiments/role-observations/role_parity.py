"""Export an isolated two-pass policy and compare it with native prefix logits."""
from types import SimpleNamespace
from zipfile import ZipFile
import json
import subprocess

import numpy as np
import torch

from bind import bind
from distribute import archive
from fit import checksum, make, pack
from prepare_roles import EDITION, HERE, NODE, OUT, REF, SOURCE, save
from role_data import check, read
from score_roles import BASE, control, header
from verify_roles import flat, offsets

SEED=731
BANK=OUT/'training-input'
PIN=read(HERE/'training-input.json')['verification']


def fresh(mode,data):
    # Growing the role table advances torch's sampler and shifts row indices.
    # Restore common rows by code from a freshly initialized control, never
    # from learned weights. The extra rows use the same native initializer.
    root,spec=control(mode)
    original=read(root.parent/'selected.json')
    prior=spec['roles']
    assert set(prior)<set(data.roles)
    torch.random.default_generator.manual_seed(SEED)
    new=make(mode,data)
    torch.random.default_generator.manual_seed(SEED)
    old=make(mode,SimpleNamespace(variant='twice',encoding='linked',
             menu=read(SOURCE/'menu.json')['catalog'],roles=prior))
    assert checksum(old)==original['initial']
    index=[0]+[1+data.roles.index(k) for k in prior]
    keep=torch.tensor([2*i+j for i in index for j in (0,1)])
    extra=torch.tensor(sorted(set(range(len(new.messages.weight)))-set(keep.tolist())))
    with torch.no_grad():
        # Continue the original RNG stream for new rows. Using the wider
        # table's default rows would duplicate eight old vectors on this host.
        values=new.messages.weight
        added=values.new_empty((len(extra),values.shape[1]))
        torch.nn.init.normal_(added,std=values.shape[1]**-.5)
        values.index_copy_(0,keep,old.messages.weight)
        values.index_copy_(0,extra,added)
        assert len(torch.unique(values[2:],dim=0))==len(values)-2
    for key,value in new.state_dict().items():
        reference=value[keep] if key=='messages.weight' else value
        assert torch.equal(reference,old.state_dict()[key]),key
    assert torch.equal(new.domain[:,:,:-2],old.domain) and not new.domain[:,:,-2:].any()
    return new


def publish(staged,target,mode,data):
    # Frozen pack() always stamps the control dataset. Its provisional bytes
    # live only inside a private temporary directory. Verify, change only this
    # manifest field, and verify the quantized tensor bytes survived exactly.
    h=header(staged)
    assert h['dataset']==EDITION['sourceMenu'] and h['mode']==mode and h['roles']==data.roles
    assert data.menu['dataset']==EDITION['dataset']
    assert h['tensors']['messages.weight']['shape'][0]==2*(1+len(data.roles))
    h['dataset']=data.menu['dataset']
    with ZipFile(staged) as z:
        body=z.read('weights')
    archive(target,{'manifest.json':json.dumps(h,sort_keys=True).encode(),'weights':body})
    with ZipFile(target) as z:
        assert header(target)==h and z.read('weights')==body


def fixture(data,raw):
    # Use the first three marked training rows at each native program length
    # used in references/parity.py. No outcomes are consulted.
    actions=np.bincount(raw['gold'][:,0])
    marked=(raw['role_span'][:,1]>0)&~raw['dev']
    idx=np.concatenate([np.flatnonzero(marked&(actions==n))[:3] for n in range(2,6)])
    assert len(idx)==12
    f=np.memmap(BANK/'bank/triples',dtype='<u4',mode='r').reshape(-1,3)
    pos=offsets(raw['sizes'])
    at=offsets(raw['lens'])
    before=offsets(actions)
    fixed=len(data.menu['public'])
    rows=[]
    cases=[]
    for i in idx:
        wires=raw['wire'][at[i]:at[i]+raw['lens'][i]]
        codes=np.concatenate([np.arange(fixed+1),wires])
        rows.append(codes)
        steps=raw['gold'][before[i]:before[i]+actions[i],1]
        cases.append(dict(types=raw['types'][codes[1:]].tolist(),steps=steps.tolist(),
                          f=[f[pos[k]:pos[k]+raw['sizes'][k]].tolist() for k in wires]))
    return idx,rows,cases


def one_cpu(data,raw,wires,case):
    # Small independent CPU construction. The GPU check uses References.batch.
    n=len(data.menu['public'])
    sizes=raw['sizes'][wires]
    at=offsets(raw['sizes'])[wires]
    features=raw['features'][flat(at,sizes)]
    terms=np.zeros((len(wires),int(max(sizes))),dtype=np.int64)
    terms[np.repeat(np.arange(len(wires)),sizes),flat(np.zeros(len(wires)),sizes)]=features[:,2]
    table=(torch.from_numpy(bind(features,offsets(sizes))),torch.tensor(terms),
           torch.tensor(sizes,dtype=torch.long))
    ids=torch.arange(n+1,len(wires))[None,:]
    steps=torch.tensor(case['steps'])
    types=torch.tensor([case['types']])
    triples=[]
    for b,pos in enumerate(case['steps']):
        for src,code in enumerate(wires[1:n+1+pos]):
            for dst,role in data.edges[data.offset[code]:data.offset[code+1]]:
                assert dst<n+pos
                shift=b*(len(wires)-1)
                triples.append([shift+src,shift+int(dst),int(role)])
    graph=torch.tensor(triples,dtype=torch.long).reshape(-1,3).T
    return table,(ids,graph),types,torch.zeros_like(steps),steps


@torch.no_grad()
def compare(net,data,folder,raw,gpu=False):
    idx,rows,cases=fixture(data,raw)
    weights=folder/'model.zip'
    provisional=folder/'native.zip'
    net.eval()
    net.load_state_dict(pack(net,data,provisional))
    publish(provisional,weights,net.mode,data)
    config=dict(data.menu,bins=16384,dim=1024)
    path=folder/'prefixes.json'
    save(path,dict(config=config,variant='twice',requests=cases))
    wasm=BASE/'preview/build/kernels.wasm'
    check(wasm,read(BASE/'preview/manifest.json')['files']['kernels.wasm'])
    answer=json.loads(subprocess.check_output([*NODE,str(REF/'parity.mjs'),str(path),str(weights),str(wasm)]))
    errors=[]
    masks=0
    for i,wires,case,js in zip(idx,rows,cases,answer,strict=True):
        if gpu:
            encoding,ids,types,batch,gold=data.batch(np.array([i]))
            steps=gold[:,1]
        else:
            encoding,ids,types,batch,steps=one_cpu(data,raw,wires,case)
        assert steps.tolist()==case['steps']
        ops,scores=net(net.embed(*encoding),ids,types,batch,steps)
        for actual,choices,want in zip(ops.cpu().numpy(),scores.cpu().numpy(),js,strict=True):
            assert np.argmax(actual)==np.argmax(want['logits'])
            errors.append(float(abs(actual-want['logits']).max()))
            # JS ends on the first empty domain and has no padding slots.
            reported=want['scores']
            arity=len(config['slots'][np.argmax(actual)])
            if len(reported)!=arity:
                assert 0<len(reported)<arity and not reported[-1]
            for row,legal in zip(choices[:len(reported)],reported,strict=True):
                assert set(np.flatnonzero(row>-1e4))==set(map(int,legal))
                if legal:
                    assert np.argmax(row)==int(max(legal,key=legal.get))
                    errors.extend(abs(float(row[int(k)])-v) for k,v in legal.items())
                masks+=1
    assert max(errors)<1e-3,max(errors) # native numerical tolerance
    return dict(decisions=sum(map(len,answer)),masks=masks,max_error=max(errors))
