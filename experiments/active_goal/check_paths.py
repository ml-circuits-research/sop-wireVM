"""Run the frozen question policy on the altered paths, using the split's public catalog."""
import json
import numpy as np
import torch
from paths import HERE,OUT,PLAN,load,sha,corpus,panel
from survey import estimator
from acquisition import Readings


def freeze(split,reader,soda):
    schema,ds = corpus(split)
    inspector = estimator(schema,None)
    _,views,info = panel(split)
    paths,ends = [],[]
    for _,t in ds:
        if not t[-1][1]:
            ends.append([reader.known[t[-2][0]]])
        for j in range(0,len(t),2):
            paths.append([reader.known[s] for s,_ in t[:j+1]])
            if t[j+1][1]:
                break
    pair = np.asarray(info['pairs'])
    selected = pair.flatten()
    assert len(paths)==len(views['native'])
    assert len(ends)==len(views['final'])
    exchanged = [paths[i][:-1]+[paths[k][-1]] for i,k in zip(selected,pair[:,::-1].flatten(),strict=True)]
    background = [paths[i][:-1]+[soda[k]] for i,k in zip(selected,info['other'],strict=True)]
    answer = {}
    path = OUT/(split+'-questions.npz')
    for label,items in [('exchange',exchanged),('background',background),('final',ends)]:
        result = []
        for sops in items:
            candidate = inspector.inspect(sops)
            result.append(int(candidate.role.item()>=0 and candidate.product.item()>=.5))
        answer[label] = np.array(result,np.int32)
        print(split,label,len(result),flush=True)
    np.savez(path,**answer)
    return dict(panel=sha(json.dumps(info).encode()),sha256=sha(path.read_bytes()))


if __name__=='__main__':
    torch.set_num_threads(1)
    reader = Readings('rvss')
    soda = [reader.known[turns[0][0]] for _,turns in corpus('soda')[1]]
    report = {s:freeze(s,reader,soda) for s in ('dev','test')}
    (HERE/'interruptions.json').write_text(json.dumps(report,indent=2)+'\n')
