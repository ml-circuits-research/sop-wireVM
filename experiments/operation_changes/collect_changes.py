"""Use the arguments of the actual operation as targets only after projection."""
from collections import Counter
import csv
from io import StringIO
import json
from multiprocessing import get_context
from time import perf_counter
from zipfile import ZipFile

import numpy as np
import torch

from bounds import HERE,STORE,q
from menus import pack
from wirevm.tools.answer_interpretation import Associations
from wirevm.tools.joint_transition import bind
from wirevm.tools.operation_changes import ObservationFrame

PLAN = q.sha((HERE/'protocol.md').read_bytes())


def associations(name):
    path = STORE.parent/'answer-interpretation'/f'{name}.zip'
    config = q.load(HERE.parent/'answer_interpretation/tables.json')[str(name)]
    assert q.sha(path.read_bytes())==config['sha256']
    with ZipFile(path) as z:
        def rows(file):
            return csv.DictReader(StringIO(z.read(file).decode()))
        pairs = {tuple(r['phrase'].split()):(r['value'],int(r['hits']),int(r['total']))
                 for r in rows('associations.csv')}
        usage = Counter({(r['role'],r['value']):int(r['count']) for r in rows('usage.csv')})
    assert len(pairs)==config['pairs']
    return Associations(pairs,usage)


@torch.inference_mode()
def examples(uid):
    fold = pack.side(uid)
    policy = pack.parent.policies[fold]
    machine = policy.base.policy.dialogue.interpreter
    prefix = []
    previous = None
    rows = []
    for i,(text,call) in enumerate(pack.ds[uid]):
        if i%2==0:
            prefix.append((text,pack.syntax[text],None))
            continue
        if call:
            name,target,_ = call
            index,c = next((j,m) for j,m in enumerate(machine.menu[name[0]],2) if m.name==name)
            local = index if previous==c.service else None
            d,_ = bind(policy,prefix,machine.context(prefix),c,local)
            space = ObservationFrame(policy,prefix,tables[fold]).project(d)
            y = space.targets(target)
            recovered = {a.key:a.values[j] for a,j in zip(space.axes,y,strict=True) if j}
            assert target.items()>=recovered.items()
            rows.append((i-1,space.features,space.boundary,space.sizes,y,len(target)-len(recovered)))
            previous = c.service
        prefix.append(('',None,call))
    return uid,rows


if __name__=='__main__':
    begin = perf_counter()
    torch.set_num_threads(1)
    pack.init('train')
    tables = [associations(side) for side in (0,1)]
    path = STORE/'examples.npz'
    x,sizes,choices,targets,steps = [],[],[],[],[]
    missed = 0
    boundary = None
    with get_context('fork').Pool(14) as pool:
        for j,(uid,items) in enumerate(pool.imap(examples,pack.ds,chunksize=6),1):
            for i,data,width,counts,y,absent in items:
                steps.append((uid,i))
                sizes.extend(counts)
                choices.append(len(counts))
                targets.extend(y)
                missed+=absent
                if counts:
                    if boundary is None:
                        boundary = width
                    assert width==boundary and len(data)==sum(counts)
                    x.append(data)
            if j%2000==0:
                print(j,len(steps),len(sizes),round(perf_counter()-begin,1),flush=True)
    matrix = np.concatenate(x)
    assert len(steps)==50623 and len(targets)==len(sizes)==208461 and np.isfinite(matrix).all()
    np.savez(path,x=matrix,sizes=sizes,roles=choices,y=targets)
    result = dict(plan=PLAN,source=q.sha((pack.HERE/'train.json').read_bytes()),sha256=q.sha(path.read_bytes()),
                  steps=q.sha(json.dumps(steps,separators=(',',':')).encode()),dialogues=len(pack.ds),
                  calls=len(steps),roles=len(sizes),rows=len(matrix),boundary=boundary,width=matrix.shape[1],
                  missing=missed,maximum=max(sizes))
    assert result['steps']==q.load(HERE.parent/'assignment_space/training.json')['locations']
    (HERE/'training.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)
