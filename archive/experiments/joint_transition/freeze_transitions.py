"""Seal index decisions before checking them against operations in the held dialogue archive."""
import json
import torch
from learn_transition import ARMS,HERE,STORE,PLAN,q,arrays,fitted,tensors
from pack_transitions import SPLITS


@torch.inference_mode()
def freeze(models,split):
    data,rows = arrays(split)
    raw,x,mask = tensors(data)
    choices = []
    for model in models:
        ids = [model.choose(model(x[b],mask[b])) for b in torch.arange(len(x)).split(1024)]
        choices.append(torch.cat(ids).tolist())
    assert len(choices)==2
    decisions = []
    for j,(_,serial,options) in enumerate(t for _,turns in rows for t in turns):
        ids = [serial,choices[0][j],choices[1][j]]
        assert all(id<2 or options[id-2][2] for id in ids)
        decisions.append(ids)
    assert len(decisions)==len(x)
    blob = json.dumps(decisions,separators=(',',':')).encode()
    (STORE/(split+'-choices.json')).write_bytes(blob)
    return dict(parent=q.sha((HERE/(split+'.json')).read_bytes()),sha256=q.sha(blob),count=len(x))


if __name__=='__main__':
    torch.set_num_threads(1)
    models = list(fitted())
    summary = dict(protocol=PLAN,fit=q.sha((HERE/'fit.json').read_bytes()),arms=ARMS)
    for split in SPLITS:
        summary[split] = freeze(models,split)
        print(split,summary[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(summary,indent=2)+'\n')
