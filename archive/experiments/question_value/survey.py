"""Score every service deletion without consulting the logged destination."""
import json
import sys
import numpy as np
import torch

from acquisition import ENTRY,ORIGIN,Readings,corpus,load,sha,read,HELD
from parents import HERE,PLAN,OUT,PRIOR,side
from wirevm.tools.question_value import QuestionEvidence,availability


def estimator(schema,fold):
    if fold is None:
        root = HERE.parents[1]/'models/toolVSS'
        a,b = root/'destination.npz',root/'disclosure.npz'
        assert sha(a.read_bytes())==load(ENTRY/'fit.json')['fits']['anticipation']['sha256']
        assert sha(b.read_bytes())==load(PRIOR/'fit.json')['models']['prefix']['sha256']
    else:
        meta = load(HERE/'parents.json')
        assert meta['protocol']==PLAN
        report = meta['folds'][fold]
        a,b = OUT/str(fold)/'anticipation.npz',OUT/str(fold)/'prefix.npz'
        assert report['held']==fold
        assert sha(a.read_bytes())==report['destination']['sha256']
        assert sha(b.read_bytes())==report['disclosure']['sha256']
    return QuestionEvidence(schema,a,b)


def prefixes(split):
    schema,ds = corpus(split)
    meta = load(ENTRY/('social.json' if split=='soda' else split+'.json'))
    path = ORIGIN/(split+'.npz')
    assert sha(path.read_bytes())==meta['sha256']
    if split=='soda':
        reader = Readings('rvss')
        syntax = {t[0][0]:reader.known[t[0][0]] for _,t in ds}
        assert sha(json.dumps([syntax[t[0][0]] for _,t in ds]).encode())==meta['readings']['readings']
    else:
        syntax,info = read(ds)
        assert info==meta['readings']
    with np.load(path,allow_pickle=False) as pkg:
        series = pkg['series']
        points,matches = (torch.from_numpy(pkg[name]) for name in ('points','matches'))
    keys,ds_idx,observed,steps = [],[],[],[]
    for d,(n,turns) in enumerate(ds):
        for i in range(0,len(turns),2):
            if series[d,i//2,2]:
                break
            keys.append((n,i))
            ds_idx.append(d)
            observed.append([syntax[s] for s,_ in turns[:i+1]])
            steps.append(i//2+1)
    if split!='train':
        assert sha(json.dumps(keys).encode())==load(PRIOR/(split+'.json'))['panel']
    records = series[ds_idx,:max(steps)].copy()
    records[np.arange(records.shape[1])[None,:]>=np.array(steps)[:,None]] = 0
    return schema,keys,observed,torch.from_numpy(records).long(),points,matches


def prepare(split):
    schema,keys,observed,series,points,matches = prefixes(split)
    services = sorted(s['service_name'] for s in schema)
    folds = (0,1) if split=='train' else (None,)
    output = {}
    covered = np.zeros(len(keys),int)
    for fold in folds:
        model = estimator(schema,fold)
        enabled = availability(model.catalog.methods,[set()]+[{s} for s in services])
        ids = [j for j,(n,_) in enumerate(keys) if fold is None or side(n)==fold]
        for start in range(0,len(ids),192):
            ix = ids[start:start+192]
            result = model.survey([observed[j] for j in ix],series[ix],points,matches,enabled)
            for k,x in vars(result).items():
                if k not in output:
                    output[k] = np.zeros((len(keys),*x.shape[1:]),dtype=x.numpy().dtype)
                output[k][ix] = x.numpy()
            covered[ix] += 1
        print(split,fold,len(ids),flush=True)
    assert (covered==1).all() and all(np.isfinite(x).all() for x in output.values())
    name = OUT/(split+'.npz')
    np.savez(name,**output)
    metadata = dict(protocol=PLAN,sha256=sha(name.read_bytes()),keys=sha(json.dumps(keys).encode()),
                    n=len(keys),width=output['signals'].shape[-1],services=services)
    (HERE/(split+'.json')).write_text(json.dumps(metadata,indent=2)+'\n')


if __name__=='__main__':
    torch.set_num_threads(1)
    for split in sys.argv[1:]:
        prepare(split)
