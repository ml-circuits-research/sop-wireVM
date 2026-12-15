"""Post-score controls on disjoint pairs from the same operation at the same step."""
from collections import defaultdict
import json
import torch
import numpy as np
from paths import HERE,load,corpus,sha,panel
from score import stats
from wirevm.tools.active_goal import Continuity


def siblings(dialogues):
    groups = defaultdict(list)
    start = 0
    for n,turns in dialogues:
        at,call = next((j-1,c) for j,(_,c) in enumerate(turns) if c)
        if at:
            i = 2*(1+int(sha(('step|'+n).encode()),16)%(at//2))
            groups[call[0],i].append((sha(('pair|'+n).encode()),start+i//2,turns[i][0]))
        start += at//2+1
    pairs = []
    for group in groups.values():
        group.sort()
        used = set()
        for j,(_,index,text) in enumerate(group):
            if j in used:
                continue
            for k in range(j+1,len(group)):
                if k not in used and group[k][2]!=text:
                    pairs.append((index,group[k][1]))
                    used.update((j,k))
                    break
    return np.array(pairs,np.int64)


def measure(net,points,native,pairs):
    original = native[pairs.flatten()].copy()
    last = (original[:,:,1]>0).sum(1)-1
    row = np.arange(len(original))
    assert np.array_equal(last[::2],last[1::2]) and (last>0).all()
    current = original.copy()
    current[row,last,1] = original[row^1,last,1]
    exchange = original.copy()
    exchange[row,last] = original[row^1,last]
    results = []
    for kind in (original,current,exchange):
        blocks = [net(s,points).numpy() for s in torch.from_numpy(kind).long().split(128)]
        results.append(np.concatenate(blocks).reshape(-1,2))
    home,one,both = results
    diff = np.stack([home-one[:,::-1],home-both[:,::-1]],2)
    score = (diff>1.e-5)+.5*(np.abs(diff)<=1.e-5)
    use = np.ones(len(pairs),bool)
    tests = dict(preference=(use,score.mean(1)[:,:,None]),
                 both=(use,(diff>1.e-5).all(1)[:,:,None]))
    return stats(np.arange(len(pairs)),tests,('message','exchange'),((1,0),))


@torch.inference_mode()
def check():
    path = HERE.parents[1]/'models/toolVSS/continuity.npz'
    assert sha(path.read_bytes())==load(HERE/'fit.json')['models']['history']['sha256']
    net = Continuity.load(path)
    outcomes = {}
    for split in ('dev','test'):
        pts,views,info = panel(split)
        points = torch.from_numpy(pts)
        same = siblings(corpus(split)[1])
        outcomes[split] = {name:measure(net,points,views['native'],ix) for name,ix in
                           [('different',np.asarray(info['pairs'])),('same',same)]}
    return outcomes


if __name__=='__main__':
    torch.set_num_threads(1)
    report = check()
    (HERE/'closer.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
