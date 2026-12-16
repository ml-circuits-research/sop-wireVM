"""Reuse the assignment trainer, changing the feature mask only."""
import json
from unittest.mock import patch
import numpy as np
import torch
import learn_changes as train
from prepare_sources import HERE,STORE,PLAN,q
from wirevm.tools.revision_model import RevisionModel
from wirevm.tools.operation_changes import padded


def models():
    spec=q.load(HERE/'fit.json')
    assert spec['plan']==PLAN and spec['training']==q.sha((HERE/'training.json').read_bytes())
    cfg=q.load(HERE/'training.json')
    result=[]
    for arm in train.MODES:
        ensemble=[]
        for s in train.SEEDS:
            meta=spec[arm][str(s)]
            path=STORE/meta['file']
            assert q.sha(path.read_bytes())==meta['sha256']
            model=RevisionModel(cfg['width'])
            with np.load(path,allow_pickle=False) as z:
                model.load_state_dict({k:torch.from_numpy(z[k]) for k in z.files})
            ensemble.append(model.eval())
        result.append(ensemble)
    return result


if __name__=='__main__':
    torch.set_num_threads(1)
    meta=q.load(HERE/'training.json')
    path=STORE/'training.npz'
    assert meta['plan']==PLAN and meta['source']==q.sha(path.read_bytes())
    with np.load(path,allow_pickle=False) as data:
        x,y,sizes,roles=(data[k] for k in ('x','y','sizes','roles'))
    assert np.all((y==-100)|((y>=0)&(y<sizes))) and len(y)==sum(roles)
    source=tuple(torch.from_numpy(b).cuda() for b in (
        np.pad(x,((1,0),(0,0))),np.pad(padded(sizes),((1,0),(0,0))),
        padded(roles),np.pad(y,(1,0),constant_values=-100)))
    result=dict(plan=PLAN,training=q.sha((HERE/'training.json').read_bytes()),device=torch.cuda.get_device_name(0))
    for arm in train.MODES:
        with patch.object(train,'STORE',STORE):
            result[arm]={str(s):train.learn(source,s,arm,dict(meta,boundary=meta['base'])) for s in train.SEEDS}
    for s in train.SEEDS:
        assert len({result[m][str(s)]['initial'] for m in train.MODES})==1
    (HERE/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
    models()
