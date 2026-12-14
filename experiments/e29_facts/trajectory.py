"""Development curves on the fixed SODA calibration split, one target per session."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import torch
from torch.nn import functional as F
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root.parent/d) for d in ('e28_scale','e25_point','e19_circuits')]
from panel import soda,base,positions
from assess import artifact
from wirevm import assistant as a,distribution,reading
from wirevm.reply import ReplyFields
from wirevm.point import load_predictor
import likelihood
import evaluate


def pairs():
    pool=soda()[:1024]
    for i,(_,uid,ts) in enumerate(pool):
        other=pool[(i+71)%len(pool)][2]
        yield [ts[:4],other[:3]+[ts[3]]]


def features(codec):
    enc=ReplyFields(8192,reading.declared_schema())
    for group in pairs():
        rows=[]
        for turns in group:
            start=1+sum(map(positions,turns[:-1]))
            sample,=codec.chunks(turns,score_from=start)
            if any(codec.ids[a.UNKNOWN] in y for _,y,_ in sample[1]):break
            assert len(sample[1])==positions(turns[-1])-1
            rows.append((sample,np.stack([enc.reply(t['circuits']) for t in turns])))
        if len(rows)==2:yield rows


@torch.inference_mode()
def main(epoch):
    assert not torch.cuda.is_available()
    torch.set_num_threads(1)
    samples=None
    result={}
    for kind in ['wire6','wire12','point6','point12','circuit6','circuit12']:
        path=artifact(kind+'-'+epoch)
        if kind.startswith('circuit'):
            net=evaluate.load(path)
        else:
            with distribution.directory(path) as folder:
                codec,net,_=load_predictor(folder)
            if samples is None:
                symbols=codec.symbols
                samples=[r for group in features(codec) for r in group]
            assert symbols==codec.symbols
        costs=[]
        for j in range(0,len(samples),8):
            group=samples[j:j+8]
            if kind.startswith('circuit'):
                seq=torch.from_numpy(np.stack([v for _,v in group]))
                pred=net(seq[:,:3],torch.tensor([[0,1,0]]*len(group)))
                z=1-F.cosine_similarity(pred,seq[:,3])
                costs.append(torch.stack((z,torch.ones_like(z)),1).numpy())
            else:
                costs.append(likelihood.score(net,codec,[r for r,_ in group]))
        totals=np.concatenate(costs).astype('d').reshape(-1,2,2)
        assert np.isfinite(totals).all() and np.all(totals[:,0,1]==totals[:,1,1])
        diff=totals[:,1,0]-totals[:,0,0]
        loss,n=totals[:,0,:].sum(axis=0)
        scale=dict(action_nll=loss/n,action_ppl=float(np.exp(loss/n))) if kind.startswith('wire') else dict(cosine=1-loss/n)
        result[kind]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),sessions=len(diff),units=int(n),
                          context_win=float(np.mean((diff>1e-7)+.5*(abs(diff)<=1e-7))),**scale)
        print(epoch,kind,result[kind],flush=True)
    dest=base/'e29/blend'/('dev-'+epoch+'.json')
    dest.with_suffix('.tmp').write_text(json.dumps(result,indent=2)+'\n')
    dest.with_suffix('.tmp').replace(dest)


if __name__=='__main__':main(sys.argv[1])
