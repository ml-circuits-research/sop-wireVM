"""Reconstruct the exact frequency model's rows before changing its estimator."""
import csv,hashlib,json,os,gzip,io
from pathlib import Path
from collections import Counter
import numpy as np
from wirevm.toolvss import ToolChat
from experiments.e63_support.assemble import build

ROOT=Path(__file__).resolve().parent
WORK=Path(os.getenv('E65_WORK','../external-data/wirevm/e65'))


def base():
    return ToolChat(io.BytesIO(build()))


def main():
    from fit import sample
    import examples
    examples.setup()
    table=base().policy
    labels={k:i for i,k in enumerate(table['names'])}
    index={k:i for i,k in enumerate(table['vocab'])}
    offsets=[0]
    ids=[]
    actions=[]
    origin=Counter()
    counts=np.zeros(table['weights'].shape,dtype=np.int32)
    for source,act,(features,key) in sample():
        origin[source]+=1
        action=labels[act]
        positions=[index[k] for k in features if k in index]
        counts[positions,action]+=1
        ids.extend(positions)
        offsets.append(len(ids))
        actions.append(action)
        if len(actions)%10000==0:
            print(len(actions),flush=True)
    old=json.loads((ROOT.parent/'e56_policy/fit.json').read_text())
    assert origin==old['origins']
    assert Counter(str(table['names'][i]) for i in actions)==old['labels']
    prior=np.bincount(actions)/len(actions)
    post=(counts+len(labels)*prior)/(counts.sum(axis=1,keepdims=True)+len(labels))
    w=np.log(post/prior)
    scale=np.maximum(abs(w).max(axis=0),1e-8)/127
    assert np.array_equal(np.round(w/scale).astype(np.int8),table['weights'])
    assert np.array_equal(scale.astype(np.float32),table['scales'])
    WORK.mkdir(exist_ok=True,parents=True)
    arrays={k:np.asarray(v,dtype='<i4') for k,v in [('actions',actions),('ids',ids),('offsets',offsets)]}
    np.savez(WORK/'training.npz',**arrays)
    desc=dict(sources=origin,rows=len(actions),features=len(index),occurrences=len(ids),
              identical_baseline_table=True,hashes={k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in arrays.items()})
    (ROOT/'training.json').write_text(json.dumps(desc,indent=2)+'\n')
    print(desc)


if __name__=='__main__':
    main()
