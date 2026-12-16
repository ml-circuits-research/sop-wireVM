"""Predict only on the decisions saved before the typed comparison saw the recorded calls."""
import json
import numpy as np
import torch
from pack_sources import HERE, OUT, PLAN, sha, load, prefixes, source, read, w
from fit_addresses import AddressModel, DEVICE, batches, tensors, gather
from wirevm.tools.address_model import select
from freeze_transfer import HERE as ROLES, OUT as PREDICTIONS
from prefixes import HERE as PARENT, SPLITS


def restore():
    meta = load(HERE/'fit.json')
    path = OUT/'addresses.npz'
    assert sha(path.read_bytes()) == meta['sha256'] and meta['protocol']==PLAN
    net = AddressModel()
    with np.load(path,allow_pickle=False) as archive:
        net.load_state_dict({k:torch.from_numpy(array) for k,array in archive.items()})
    return net.to(DEVICE).eval()


def parent(split):
    report = load(ROLES/'frozen.json')['held'][split]
    raw = (PREDICTIONS/(split+'.json')).read_bytes()
    assert sha(raw)==report['sha256']
    return {tuple(p['key']):p for p in json.loads(raw)}


def matrices(split):
    schema,ds = source(split)
    syntax,meta = read(ds)
    assert meta==load(PARENT/'frame-bindings.json')['framed'][split]['inputs']
    methods,queries = w.coordinates(schema)
    prior = parent(split)
    keys, tasks, rows, matrices = [],[],[],[]
    offset = 0
    selected = {n for n,_ in prior}
    for n,turns in ds:
        if n not in selected:
            continue
        for i,mem in prefixes(turns,syntax):
            p = prior.get((n,i))
            if not p:
                continue
            keys.append((n,i))
            menu = methods[tuple(p['method'])]
            for role,qid in menu.items():
                rows.append((offset,mem.length,qid,i+1))
                tasks.append((n,i,role,mem))
        offset += mem.length
        matrices.append(mem.matrix())
    assert len(keys)==len(prior)
    return dict(tokens=np.vstack(matrices), queries=queries, index=np.asarray(rows,np.int32)), tasks, prior


@torch.inference_mode()
def freeze(model,split):
    matrix, tasks, prior = matrices(split)
    x = tensors(matrix)
    decisions = {key:{} for key in prior}
    for width,idx in batches(matrix['index']):
        ids = torch.as_tensor(idx,device=DEVICE)
        scores = model(*gather(x,ids,width))
        chosen = select(scores,width).cpu().tolist()
        for row, (first,last) in zip(idx,chosen,strict=True):
            n,i,k,mem = tasks[row]
            witness = mem.witness(first,last,i) if first>=0 else None
            decisions[n,i][k] = witness
    raw = json.dumps([[*key,values] for key,values in decisions.items()],separators=(',',':')).encode()
    (OUT/(split+'-addresses.json')).write_bytes(raw)
    return dict(sha256=sha(raw), queries=len(tasks), selected=len(prior),
                pointers=sum(v is not None for fields in decisions.values() for v in fields.values()))


if __name__=='__main__':
    model=restore()
    results = dict(protocol=PLAN,fit=load(HERE/'fit.json')['sha256'],held={})
    for split in SPLITS[1:]:
        results['held'][split]=freeze(model,split)
        print(split, results['held'][split], flush=True)
    (HERE/'frozen.json').write_text(json.dumps(results,indent=2)+'\n')
