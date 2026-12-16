"""Reconstruct fixed movements and typed candidates, keeping logged outcomes out of inference."""
import json

import numpy as np
import torch

from binder import side
from calendar_frame import framed
from pack_sources import w, prefixes
from partition import HERE, OUT, PLAN, TEXT, TEXT_META, load, source, sha
from prefixes import SPLITS
from reviews import proposals
from freeze_addresses import restore, matrices
from fit_addresses import AddressModel, batches, tensors, gather, DEVICE
from wirevm.tools import role_transfer as tr
from wirevm.tools.address_model import select


def extend(counts,catalog):
    return tr.ExtendingCodec(framed(counts,catalog),tr.UnitVocabulary.learn(counts).extend(catalog))


def unpack(split):
    result, keys, answers = proposals(split, extend)
    if split != 'train':
        assert not answers
    return {keys[pos]:(c,r) for pos,c,r in result}, {keys[k]:v for k,v in answers.items()}


def pointer(fold):
    meta = load(HERE/'partitions.json')
    assert meta['protocol'] == PLAN
    ref = meta['folds'][fold]
    path = OUT/str(fold)/'addresses.npz'
    assert ref['held']==fold and ref['fit']['sha256']==sha(path.read_bytes())
    model = AddressModel()
    with np.load(path,allow_pickle=False) as weights:
        model.load_state_dict({k:torch.from_numpy(v) for k,v in weights.items()})
    return model.eval().to(DEVICE)


def train_matrices(items):
    schema,ds = source('train')
    menus,queries = w.coordinates(schema)
    needed = {n for n,_ in items}
    with (TEXT/'cache/spacy-direct-en_core_web_lg.jsonl').open() as f:
        syntax = {r['text']:r['sop'] for r in map(json.loads,f)}
    texts = sorted({s for _,turns in ds for s,_ in turns})
    digest = sha(json.dumps([(s,syntax[s]) for s in texts]).encode())
    assert digest == load(TEXT_META/'train.json')['digest']
    matrices_, rows, tasks = [], [], []
    offset = 0
    for n,turns in ds:
        if n not in needed:
            continue
        for i,mem in prefixes(turns,syntax):
            if (n,i) in items:
                c,_ = items[n,i]
                for role, qid in menus[c.name].items():
                    rows.append((offset,mem.length,qid,i+1))
                    tasks.append((n,i,role,mem))
        offset += mem.length
        matrices_.append(mem.matrix())
    return dict(tokens=np.vstack(matrices_),queries=queries,index=np.asarray(rows,np.int32)),tasks


@torch.inference_mode()
def collect(split, items):
    training = split=='train'
    if training:
        matrix,tasks = train_matrices(items)
    else:
        matrix,tasks,parent = matrices(split)
        assert set(items)==set(parent)
        for key,(c,r) in items.items():
            p = parent[key]
            assert c.name==tuple(p['method']) and list(r.holes)==p['holes']
            assert {k:l.value for k,l in r.identified.items()}==p['values']
    print('sources',split,len(tasks),flush=True)
    x = tensors(matrix)
    store = {k:{} for k in items}
    folds = np.array([side(n) if training else 0 for n,_,_,_ in tasks])
    for fold in np.unique(folds):
        model = pointer(int(fold)) if training else restore()
        selected = np.flatnonzero(folds==fold)
        for width,ix in batches(matrix['index'][selected]):
            idx = selected[ix]
            ids = torch.as_tensor(idx,device=DEVICE)
            logits = model(*gather(x,ids,width))
            addresses = select(logits,width).cpu().tolist()
            dist = torch.softmax(logits,1)
            top = torch.topk(dist,2,dim=1).values
            confidence = torch.column_stack((dist[:,0], top)).cpu().tolist()
            for row,(a,b),conf in zip(idx,addresses,confidence,strict=True):
                n,i,k,mem = tasks[row]
                source_ = mem.witness(a,b,i) if a>=0 else None
                store[n,i][k] = (source_,conf)
    if not training:
        frozen = load(TEXT_META/'frozen.json')['held'][split]
        raw = (TEXT/(split+'-addresses.json')).read_bytes()
        assert sha(raw)==frozen['sha256']
        for name,i,record in json.loads(raw):
            assert record == {k:list(v[0]) if v[0] else None for k,v in store[name,i].items()}
    return store
