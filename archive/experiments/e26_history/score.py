"""Reuse E25 inputs and teacher-forced metrics. Keep test answers out of generation."""
import json,time,sys,os
from pathlib import Path
import torch,numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e25_point'))
from panel import base
import likelihood,history
from wirevm import distribution
from wirevm.point import load_predictor
work=base/'e26'
work.mkdir(exist_ok=True)

def wait(tag):
    if tag=='brief':return base/'models/e18/wave-22/brief'
    for _ in range(500):
        if (root/tag/'train.json').is_file():return base/'models/e26'/tag
        time.sleep(3)
    raise TimeoutError(tag)
def load(tag):
    with distribution.directory(wait(tag)/'chat.zip') as folder:
        codec,net,_=load_predictor(folder)
    return codec,net
@torch.inference_mode()
def evaluate(tags):
    torch.set_num_threads(1)
    codec,_=load('brief')
    direct=list(likelihood.cases(codec))
    paired=list(history.cases(codec))
    assert len(direct)==3491 and len(paired)==2633
    for tag in tags:
        coder,net=load(tag)
        assert coder.ids==codec.ids and coder.copy_values==codec.copy_values
        points=[]
        for i in range(0,len(direct),6):
            part=direct[i:i+6]
            data=likelihood.score(net,codec,[x for _,rows in part for x in rows]).reshape(len(part),6,2)
            points.extend((k,x) for (k,_),x in zip(part,data,strict=True))
        result=likelihood.report(tag,points)
        scores=[]
        for i in range(0,len(paired),16):
            scores.append(likelihood.score(net,codec,[x for rows in paired[i:i+16] for x in rows]))
        y=np.concatenate(scores).reshape(-1,2,2)
        cost=y[:,:,0]/y[:,:,1]
        delta=cost[:,1]-cost[:,0]
        credit=(delta>1e-6)+.5*(np.abs(delta)<=1e-6)
        result.update(history_n=len(paired),history=float(credit.mean()),gain=float(delta.mean()))
        if tag=='brief':
            ref=root.parent/'e25_point'
            old=json.loads((ref/'e18-likelihood.json').read_text())
            assert old['four_way_top1']==result['four_way_top1']
            assert json.loads((ref/'e18-history.json').read_text())['preferred']==result['history']
        np.savez_compressed(work/(tag+'-scores.npz'),indices=[k for k,_ in points],costs=[x for _,x in points],prior=credit)
        (root/(tag+'-scores.json')).write_text(json.dumps(result,indent=2)+'\n')
        print(tag,result['history'],result['four_way_top1'],result['action_perplexity'],flush=True)
if __name__=='__main__':evaluate(sys.argv[1:])
