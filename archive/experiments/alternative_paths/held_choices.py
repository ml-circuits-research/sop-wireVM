"""Reconstruct first-seed argument evidence, verifying each candidate against the sealed log."""
from multiprocessing import get_context
import json
from time import perf_counter
import numpy as np
import torch

from fold_arguments import HERE, STORE, DESIGN, FIRST, q, pack
from score_changes import load_sealed
from freeze_changes import VIEWS, ORDER, load, proposal_spaces, PARENT as ROOT, names, archive
from wirevm.tools.conditional_action import alternatives

REL = ORDER.index(f'relative_{FIRST}')


@torch.inference_mode()
def rebuild(uid):
    spaces = proposal_spaces(uid,source[uid],view,table)
    pairs,x = alternatives(spaces,net,boundary)
    i=0
    for menu,_,_ in previous[uid]:
        for name,tx,step,opts in menu:
            p = pairs[i]
            for k,d in ((0,p.original),(REL,p.revised)):
                assert (d.values if d.complete else None)==opts[k],(uid,i,k)
                assert d.projection.contract.name==tuple(name)
            i+=1
    assert i==len(pairs)
    return x


if __name__=='__main__':
    torch.set_num_threads(1)
    boundary,nets,table,_ = load()
    net,relative = nets[REL-1]
    assert relative
    ref = HERE.parent/'operation_changes/frozen.json'
    previous_info = q.load(ref)
    frozen = dict(protocol=DESIGN,parent=q.sha(ref.read_bytes()))
    begin = perf_counter()
    for split in pack.SPLITS:
        names.setup(split)
        frozen[split] = {}
        for view in VIEWS:
            records,_ = archive(split,view,q.load(ROOT/'frozen.json')[split][view])
            source = dict(records)
            previous = dict(load_sealed(previous_info,split,view))
            assert list(source)==list(previous)==list(q.ds)
            target = STORE/f'{split}-{view}.npy'
            if not target.exists():
                with get_context('fork').Pool(7) as pool:
                    features=[]
                    for i,result in enumerate(pool.imap(rebuild,source,chunksize=5),1):
                        features.append(result)
                        if i%500==0:
                            print(split,view,i,round(perf_counter()-begin,2),flush=True)
                matrix = np.concatenate(features)
                assert np.isfinite(matrix).all()
                np.save(target,matrix)
            else:
                raise FileExistsError('Use a fresh output directory for held choices')
            frozen[split][view] = dict(file=target.name,sha256=q.sha(target.read_bytes()),
                                       proposals=len(matrix),features=matrix.shape[1])
            print(split,view,len(matrix),round(perf_counter()-begin,2),flush=True)
    (HERE/'held.json').write_text(json.dumps(frozen,indent=2)+'\n')
