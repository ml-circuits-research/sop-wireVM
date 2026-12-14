"""Hold the current message, answer and all absolute positions fixed. Swap earlier dialogue only."""
from collections import defaultdict
import torch,json,numpy as np
from likelihood import load,score,a
from panel import soda,positions,root

def cases(codec):
    groups=defaultdict(list)
    for _,uid,ts in soda()[1024:]:
        groups[sum(map(positions,ts[:2]))].append(ts)
    for group in groups.values():
        if len(group)<2:continue
        for i,ts in enumerate(group):
            alt=group[(i+1)%len(group)]
            if [x['text'] for x in ts[:2]]==[x['text'] for x in alt[:2]]:continue
            pair=[]
            for context in [ts[:2],alt[:2]]:
                (example,)=codec.chunks(context+ts[2:4],score_from=sum(map(positions,ts[:3]))+1)
                if any(codec.ids[a.UNKNOWN] in ids for _,ids,_ in example[1]):break
                pair.append(example)
            if len(pair)==2:yield pair

@torch.inference_mode()
def run(tags):
    torch.set_num_threads(1)
    samples=None
    for tag in tags:
        codec,net=load(tag)
        if samples is None:
            samples=list(cases(codec))
            ids=codec.ids
        assert ids==codec.ids
        rows=[]
        for j in range(0,len(samples),16):
            rows.append(score(net,codec,[p for pair in samples[j:j+16] for p in pair]))
        x=np.concatenate(rows).reshape(-1,2,2)
        cost=x[:,:,0]/x[:,:,1]
        delta=cost[:,1]-cost[:,0]
        credit=(delta>1e-6)+.5*(np.abs(delta)<=1e-6)
        result=dict(n=len(delta),preferred=float(credit.mean()),ties=int((credit==.5).sum()),
                    mean_cost_saved=float(delta.mean()))
        (root/(tag+'-history.json')).write_text(json.dumps(result,indent=2)+'\n')
        print(tag,result,flush=True)

if __name__=='__main__':
    import sys
    run(sys.argv[1:])
