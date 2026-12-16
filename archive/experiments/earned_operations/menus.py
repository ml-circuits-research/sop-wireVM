"""Cache causal proposal matrices and alternatives. No evaluation target enters the matrices."""
from multiprocessing import get_context
import json
import os
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

from risk_replay import q, pack, names
from wirevm.tools.joint_transition import transitions

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ['W'])
VIEWS = ('hidden','visible')


@torch.inference_mode()
def menus(uid):
    turns = q.ds[uid]
    histories = [[],[]]
    output = [[],[]]
    for i in range(0,len(turns),2):
        text = turns[i][0]
        for j,prefix in enumerate(histories):
            prefix.append((text,q.syntax[text],None))
            if j and not i:
                output[1].append(output[0][-1])
                continue
            view = names.table.alternate(prefix,names.table.episode(prefix),names.syntax.__getitem__)
            menu = transitions(q.policy,prefix,binding_view=view)
            output[j].append((menu.features,menu.move,[pack.key(o) for o in menu.decisions]))
        # Later prefixes may be used for hidden scoring only if every previous prediction agrees.
        system,call = turns[i+1]
        histories[0].append(('',None,call))
        histories[1].append((system,q.syntax.get(system),call))
    return uid,output


def write(split):
    names.setup(split)
    begin = perf_counter()
    data = [([],[],[0]),([],[],[0])]
    with get_context('fork').Pool(15) as pool:
        for i,(uid,output) in enumerate(pool.imap(menus,q.ds,chunksize=6),1):
            for (features,dialogs,offset),steps in zip(data,output,strict=True):
                series = []
                for x,move,actions in steps:
                    assert len(x)==len(actions) and np.isfinite(x).all()
                    offset.append(offset[-1]+len(x))
                    features.append(x)
                    series.append((move,actions))
                dialogs.append((uid,series))
            if i%1000==0:
                print(split,i,round(perf_counter()-begin,2),flush=True)
    archive = {}
    for k,(blocks,records,steps) in zip(VIEWS,data,strict=True):
        path = STORE/(split+'-'+k)
        text = path.with_suffix('.json')
        array = path.with_suffix('.npz')
        text.write_text(json.dumps(records,sort_keys=True,separators=(',',':')))
        np.savez(array,features=np.concatenate(blocks),steps=np.asarray(steps))
        archive[k]=dict(rows=q.sha(text.read_bytes()),matrix=q.sha(array.read_bytes()),n=len(records),
                        steps=len(blocks),candidates=steps[-1])
    (STORE/(split+'-menus.json')).write_text(json.dumps(archive,indent=2)+'\n')
    print(split,archive['hidden'],round(perf_counter()-begin,2),flush=True)


if __name__=='__main__':
    torch.set_num_threads(1)
    for part in pack.SPLITS:
        write(part)
