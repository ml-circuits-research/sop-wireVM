"""Verify temporal isolation and the two restricted views on train."""
import json
import numpy as np
import torch

from learn import arrays, Selector, DEVICE
from prefixes import OUT, HERE, SEEDS, VIEWS, sha


def check():
    data, _ = arrays('train')
    seed = SEEDS[0]
    raw = (OUT/f'trajectory-{seed}.npz').read_bytes()
    meta = json.loads((OUT/'trajectory-fit.json').read_text())['fits'][str(seed)]
    assert sha(raw) == meta['sha256']
    net = Selector(data['contexts'].shape[-1])
    with np.load(OUT/f'trajectory-{seed}.npz', allow_pickle=False) as pkg:
        net.load_state_dict({k: torch.from_numpy(v) for k, v in pkg.items()})
    net = net.to(DEVICE).eval()
    batch = torch.arange(512, device=DEVICE)
    seq = data['series'][batch]
    chosen = (seq[:, :, 2] > 0)
    flips = torch.roll(seq, shifts=1, dims=0)
    split = seq.shape[1]//3
    has_past = chosen[:, split]
    assert has_past.any()
    estimates = {}
    with torch.inference_mode():
        for view in VIEWS:
            ref = net(data, batch, view)
            changed = seq.clone()
            changed[:, split+1:] = flips[:, split+1:]
            later = net(dict(data, series=changed), batch, view)
            assert torch.equal(ref[:, :split+1], later[:, :split+1])
            changed = seq.clone()
            changed[:, :split, :2] = flips[:, :split, :2]
            earlier = net(dict(data, series=changed), batch, view)
            gap = torch.abs(earlier[:, split]-ref[:, split]).amax(-1)
            estimates[view] = dict(changed_by_earlier=int((gap[has_past] > 0).sum()),
                                   eligible=int(has_past.sum()))
            if view != 'trajectory':
                assert torch.equal(earlier[:, split:], ref[:, split:])
            if view == 'current':
                changed = seq.clone()
                changed[:, :, 0] = flips[:, :, 0]
                revised = net(dict(data, series=changed), batch, view)
                assert torch.equal(ref, revised)
            if view == 'trajectory':
                assert estimates[view]['changed_by_earlier'] > 0
    return estimates


if __name__ == '__main__':
    result = check()
    print(result)
    (HERE/'invariants.json').write_text(json.dumps(result, indent=2)+'\n')
