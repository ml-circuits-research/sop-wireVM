"""E40. Same seed, architecture, rows, 5 x 10,136 draws. Only the sampling distribution changes."""
from train import bank,cert,prepare,Model,NAMES,work,root,surfaces,grade
import json,random,time
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np


def measure(pred,gold):
    by=grade(pred,gold)
    by['predicted']=Counter(surfaces[i] for i in pred)
    by['macro_recall']=float(np.mean([by['by_family'][k]/n for k,n in by['counts'].items()]))
    return by


def compare(before,after,gold,sessions):
    changes=defaultdict(list)
    for a,b,y,s in zip(before,after,gold,sessions,strict=True):
        changes[s].append(int(b==y)-int(a==y))
    delta=np.array([(sum(ds),len(ds)) for ds in changes.values()])
    rng=np.random.default_rng(137)
    sums=delta[rng.integers(len(delta),size=(2000,len(delta)))].sum(1)
    return dict(sessions=len(changes),delta=float(delta[:,0].sum()/delta[:,1].sum()),
                ci=np.quantile(sums[:,0]/sums[:,1],[.025,.975]).tolist())


def main():
    start=time.monotonic()
    rows=[json.loads(line) for line in (work/'pairs.jsonl').read_text().splitlines()]
    train=[r for r in rows if r[0]<120]
    held=[r for r in rows if r[0]>=120]
    labels=defaultdict(list)
    checks=[]
    with ProcessPoolExecutor(6) as pool:
        for ix,(C,S,label,indices,_) in enumerate(pool.map(prepare,train+held,chunksize=20)):
            if ix<len(train):
                labels[bank[indices[label]][0]].append((C,S,label))
            else:
                checks.append((C,S,label,indices))
    print('counts',{k:len(v) for k,v in labels.items()},flush=True)
    assert len(train)==10136 and len(checks)==1630
    sampler=random.Random(131)
    model=Model(names=NAMES,seed=1)
    for epoch in range(5):
        examples=[sampler.choice(labels[sampler.choice(sorted(labels))]) for _ in train]
        model.fit(examples,epochs=1)
        print('epoch',epoch+1,round(time.monotonic()-start,1),flush=True)
    model.save(work/'balanced.npz')
    pred=[]
    gold=[]
    for C,S,label,indices in checks:
        logits=model.forward(C.astype(np.float32),S)[2]
        pred.append(indices[int(logits.argmax())])
        gold.append(indices[label])
    n=len(gold)
    orig=json.loads((work/'predictions.json').read_text())
    before,shuffled=orig[:n],orig[n:]
    sessions=[(r[0],r[1]) for r in held]
    report=dict(observed=measure(before,gold),balanced=measure(pred,gold),
                history_effect=compare(shuffled,before,gold,sessions),
                sampling_effect=compare(before,pred,gold,sessions))
    (root/'balanced.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['balanced'],flush=True)


if __name__=='__main__':
    main()
