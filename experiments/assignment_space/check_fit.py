"""Check packing against the raw training arrays and compare conditional training accuracy."""
import json
import numpy as np
import torch
from fit_space import load_model,load_training,pack,HERE


@torch.inference_mode()
def check():
    data = load_training()
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    net = load_model().to(device)
    x,index,h,active,links,y = pack(data,device)
    pos = offline = step = correct = complete = total = switches = 0
    for ids in torch.arange(len(y),device=device).split(256):
        k = index[ids]
        real = k!=0
        active_steps = active[ids]
        t = y[ids]
        # Reassemble all feature, source and intervention-label sequences.
        values = x[k]
        n = int(real.sum())
        assert torch.equal(values[real],x[pos+1:pos+1+n])
        pos += n
        mask = real[...,None] & active_steps[:,None,None,:]
        edges = links[k]
        unpadded = edges[mask].cpu().numpy()
        np.testing.assert_array_equal(unpadded,data['links'][offline:offline+len(unpadded)])
        offline += len(unpadded)
        targets = t[real.any(2)].cpu().numpy()
        np.testing.assert_array_equal(targets,data['targets'][step:step+len(targets)])
        step += len(targets)
        prior,logp = net(values,real,h[ids],active_steps,edges)
        prob = (prior[:,None,None,:]+logp).logsumexp(-1)
        selected = prob.masked_fill(~real,-torch.inf).argmax(2)
        valid = real.any(2)
        right = (selected==t)
        total += int(((t>=0) | ~valid).all(1).sum())
        complete += int((right | ~valid).all(1).sum())
        correct += int(right.sum())
        winners = logp.argmax(2)
        any_change = ((winners!=winners[:,:,:1]) & valid[...,None] & active_steps[:,None,:]).any(-1)
        switches += int((any_change.sum(1)>=2).sum())
    assert (pos,offline,step)==tuple(len(data[k]) for k in ('x','links','targets'))
    return dict(roles=step,supervised=int((y>=0).sum()),correct_roles=correct,available=total,
                marginal_exact=complete,calls=len(y),two_mode_changes=switches,edges_checked=offline)


if __name__=='__main__':
    torch.set_num_threads(1)
    out = check()
    print(out)
    (HERE/'check.json').write_text(json.dumps(out,indent=2)+'\n')
