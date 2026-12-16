"""A shared operating threshold selected without the test outcomes."""
import csv,hashlib,gzip,io,json
import numpy as np
from wirevm.tools import context_tone,reaction_evidence
from wirevm.toolvss import ToolChat
from learn_tone import examples
from baseline import base,WORK,ROOT
from react_data import inputs,TONES


def score(source,policy):
    for target,sentences in source:
        old=context_tone.predict(context_tone.observations(sentences),policy['context_map'])
        result=None if old else reaction_evidence.estimate(sentences,policy)
        yield target,(result or {}).get('action'),(result or {}).get('probability',0.)


def soda():
    h=hashlib.sha256()
    for i in range(110,120):
        h.update(gzip.decompress((WORK/f'{i:03}.jsonl.gz').read_bytes()))
        yield from inputs(i)
    assert h.hexdigest()==json.loads((ROOT/'source.json').read_text())['validation']['input_sha256']


def run():
    policy=ToolChat(io.BytesIO(base('e63'))).policy
    with np.load(WORK/'raw.npz',allow_pickle=False) as z:
        extra=dict(z)
    policy.update(extra)
    val=list(score(soda(),policy))
    comments=list(score(examples('dev'),policy))
    polar=sum(s!='other' for s,_,_ in comments)
    rest=len(comments)-polar
    trials=[]
    best=None
    for t in range(30,96,5):
        threshold=t/100
        accepted=[(y,a) for y,a,p in val if p>=threshold]
        n=len(accepted)
        exact=sum(y==a for y,a in accepted)
        conflict=sum(y in TONES and TONES[y]!=TONES[a] for y,a in accepted)
        wrong=sum(y!='other' and y!=TONES[a] for y,a,p in comments if p>=threshold)
        false=sum(y=='other' for y,a,p in comments if p>=threshold)
        ok=bool(n and exact*2>=n and conflict*100<=3*n and wrong*200<=polar and false*50<=rest)
        trials.append([threshold,n,exact,conflict,wrong,false,int(ok)])
        if ok and (best is None or (exact,threshold)>best):
            best=exact,threshold
    with (ROOT/'calibration.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['threshold','proposed','exact','opposite','dev_opposite','dev_polar_on_other','eligible'])
        w.writerows(trials)
    summary=dict(validation=len(val),dev_polar=polar,dev_other=rest,threshold=best[1] if best else None)
    print(summary,flush=True)
    (ROOT/'calibration.json').write_text(json.dumps(summary,indent=2)+'\n')
    if best:
        extra.update(reaction_threshold=np.array([best[1]],np.float64),
                     reaction_replace=np.array(['understand','ack','clarify','surprise']))
        np.savez_compressed(ROOT/'reactions.npz',**extra)


if __name__=='__main__':
    run()
