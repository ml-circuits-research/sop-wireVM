"""Fit additive argument logits on ordered siblings while keeping both policies frozen.

Only slots targeting an object can carry the feature. Every training observation
uses the actual prefix before that call. Data outside train never enter fit().
"""
from collections import defaultdict
import sys
import torch
from play import *
from wirevm.tools.editor_policy import occurrences
from wirevm.tools.editor import OBJECT_TYPES, TYPES

def samples():
    for group in episodes(('train',)):
        for row in group:
            calls=parse(row['calls'])
            if not any(TYPES[w.type,k] in OBJECT_TYPES or TYPES[w.type,k]=='draw.object'
                       for w in calls for k,_ in w.refs()):
                continue
            inputs=parse(row['input'])
            if not occurrences(inputs):
                continue
            trace=parse(row['trace'])
            prefix=[]
            for w in trace:
                if w.type.startswith('tool.'):
                    if w.type not in OPS:break
                    rep=Representation(parse(row['state']),inputs,ordered=False)
                    for step in prefix:rep.add(step)
                    if rep.candidates:
                        yield rep,w
                    prefix.append([])
                prefix[-1].append(w)

def fit(rows):
    # Each coefficient is shared by all terms in a slot role across the corpus.
    vocabulary=sorted({k for _,keys,_ in rows for ks in keys for k in ks})
    ids={k:i for i,k in enumerate(vocabulary)}
    width=max(len(logits) for logits,_,_ in rows)
    base=torch.full((len(rows),width),-1e4,dtype=torch.float64)
    design=torch.zeros((len(rows),width,len(ids)),dtype=torch.float64)
    y=[]
    for i,(logits,keys,target) in enumerate(rows):
        y.append(target)
        base[i,:len(logits)]=torch.as_tensor(logits)
        for j,ks in enumerate(keys):
            for k in ks:design[i,j,ids[k]]=1
    y=torch.tensor(y)
    w=torch.zeros(len(ids),dtype=torch.float64,requires_grad=True)
    opt=torch.optim.LBFGS([w],max_iter=60,line_search_fn='strong_wolfe')
    def closure():
        opt.zero_grad()
        z=base+design@w
        loss=torch.nn.functional.cross_entropy(z,y,reduction='sum')+0.5*w.square().sum()
        loss.backward()
        return loss
    opt.step(closure)
    return {k:round(w.detach()[j].item(),6) for k,j in ids.items()}

def train(out):
    modes={k:Wires(k,'cuda',correction={}) for k in ('toolVSS','wireVSS')}
    data={k:defaultdict(list) for k in modes}
    def process(rows):
        reps,targets=zip(*rows)
        actions=[OPS.index(w.type) for w in targets]
        for mode,m in modes.items():
            scores=m.predict(reps,actions)
            for r,w,z,op in zip(reps,targets,scores,actions,strict=True):
                for j,slot in enumerate(SLOTS[op]):
                    candidates=np.flatnonzero(z[j]>-1e4).tolist()
                    keys=[r.candidates.get(c,[]) for c in candidates]
                    if not any(keys) or len(candidates)<2:continue
                    expected=candidates.index(r.address[w.get(slot)])
                    data[mode][w.type+'/'+slot].append((z[j,candidates],keys,expected))
    chunk=[]
    for pair in samples():
        chunk.append(pair)
        if len(chunk)==128:
            process(chunk)
            chunk=[]
    if chunk:process(chunk)
    for mode,groups in data.items():
        weights={k:fit(rows) for k,rows in sorted(groups.items())}
        print(mode,len(weights),sum(map(len,weights.values())),sum(map(len,groups.values())),flush=True)
        (out/(mode+'-order.json')).write_text(json.dumps(dict(dataset=fingerprint(),mode=mode,
            examples={k:len(v) for k,v in groups.items()},weights=weights),indent=2,sort_keys=True)+'\n')

def selection_only(source,out):
    # Limit use of the supplemental weights to the two constructors of draw.selection.
    for mode in ('wireVSS','toolVSS'):
        filename=mode+'-order.json'
        params=json.loads((source/filename).read_text())
        for key in ('weights','examples'):
            params[key]={k:v for k,v in params[key].items()
                         if k.split('/')[0] in ('tool.draw-pair','tool.draw-include')}
        (out/filename).write_text(json.dumps(params,indent=2,sort_keys=True)+'\n')

def measure(out):
    import compare
    compare.WORK=out
    for mode in ('wireVSS','toolVSS'):
        params=json.loads((out/(mode+'-order.json')).read_text())
        assert params['dataset']==fingerprint()
        model=Wires(mode,'cuda',correction=params['weights'])
        for split in ('dev','test'):
            compare.evaluate(mode,model,split,96)

if __name__=='__main__':
    # Reproduce the role fit before the separate catalog compatibility correction.
    import wirevm.tools.editor_policy as policy
    policy.SHAPE_FEATURES=frozenset(policy.BOOK['shape'])
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    if len(sys.argv)>2:selection_only(Path(sys.argv[2]),out)
    else:train(out)
    measure(out)
