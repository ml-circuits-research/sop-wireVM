"""Pair initializations on an identical route schedule and retain every result."""
import json
import torch

from learn_routes import q, STORE, HERE, FIT, inputs, fit, policies, Acquisition, SEED

REPEAT = HERE/'replication-fit.json'
DESIGN = q.sha((HERE/'replication.md').read_bytes())
SEEDS = tuple(range(SEED,SEED+5))


def path(seed,aug):
    return STORE/f'repeat-{seed}-{int(aug)}.npz'


def all_models():
    obj=q.load(REPEAT)
    assert obj['design']==DESIGN and obj['parent']==q.sha(FIT.read_bytes())
    out=[]
    for seed in SEEDS:
        for aug in (False,True):
            file=path(seed,aug)
            assert q.sha(file.read_bytes())==obj['versions'][file.stem]['sha256']
            out.append(Acquisition.load(file))
    return out


if __name__=='__main__':
    torch.set_num_threads(2)
    bundle=inputs()
    originals=policies()
    records={}
    parent=q.load(FIT)
    for seed in SEEDS:
        for aug in (False,True):
            net,epochs=fit(bundle,seed,aug)
            if aug:
                assert [e['schedule'] for e in epochs]==[e['schedule'] for e in parent['epochs']]
            if seed==SEED:
                for k,t in originals[int(aug)].state_dict().items():
                    assert torch.equal(net.state_dict()[k],t), (k,(net.state_dict()[k]-t).abs().max().item())
            file=path(seed,aug)
            net.save(file)
            records[file.stem]=dict(seed=seed,augmented=aug,sha256=q.sha(file.read_bytes()),
                                    losses=[t['loss'] for t in epochs],updates=sum(t['updates'] for t in epochs))
            print(seed,aug,records[file.stem],flush=True)
    REPEAT.write_text(json.dumps(dict(parent=q.sha(FIT.read_bytes()),design=DESIGN,versions=records),indent=2)+'\n')
