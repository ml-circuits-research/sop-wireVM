"""Teacher-forced point angles and best literal cosine against the existing codebook."""
from pathlib import Path
import json,hashlib,sys,os
import numpy as np
import torch
from wirevm.point import load_predictor
from wirevm.sop import STR
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e25_point'))
from panel import soda,base


def grade(rows,t):
    keep=rows[:,0]>=t
    yes=rows[:,1]==1
    return dict(fields=len(rows),correct=int(sum(yes)),accepted=int(sum(keep)),
                correct_accepted=int(sum(yes & keep)),
                precision=round(float(yes[keep].mean()),5) if keep.any() else None,
                coverage=round(float(keep.mean()),5))


@torch.inference_mode()
def run():
    torch.set_num_threads(1)
    assert not torch.cuda.is_available()
    path=Path(sys.argv[1]) if len(sys.argv)>1 else base/'e28/paired/point-wave-22'
    codec,net,_=load_predictor(path)
    enc=codec.enc
    words=list(codec.vocab)
    book=np.stack([enc.value_code(STR,v) for v in words])
    angles=[]
    sessions=soda()
    def measure(subset):
        rows=[]
        for start in range(0,len(subset),16):
            groups=[list(codec.rows(ts[:4])) for _,_,ts in subset[start:start+16]]
            batch=np.zeros((len(groups),max(map(len,groups)),2432),'f')
            for i,g in enumerate(groups):
                batch[i,:len(g)]=[x for x,_,_ in g]
            pred=net.project(net.encode(torch.from_numpy(batch))).numpy()
            queries=[]
            for i,g in enumerate(groups):
                source={}
                for j,(target,_,labels) in enumerate(g):
                    source.update(dict.fromkeys(g[j][1]))
                    if not labels or labels[0][0]!='type':continue
                    extra={v:enc.value_code(STR,v) for v in source if v not in codec.vocab}
                    p=pred[i,j-1]
                    angles.append(float(p@target[:2048]/2048))
                    for slot,(k,val) in enumerate(zip(labels[1:-1:2],labels[2:-1:2],strict=True)):
                        if val[0]!=STR:continue
                        q=p*enc.tag(k[1],slot,k[2])
                        queries.append((q,val[1],extra,val[1] in source))
            if not queries:continue
            dots=np.stack([q[0] for q in queries])@book.T
            for (q,v,extra,seen),s in zip(queries,dots,strict=True):
                a=s.argmax()
                best=max([(s[a],words[a])]+[(q@vec,key) for key,vec in extra.items()])
                rows.append([best[0]/2048,int(best[1]==v),int(seen),int(v in codec.vocab)])
        return np.array(rows)
    cal=measure(sessions[:256])
    stop=len(angles)
    test=measure(sessions[1536:1792])
    # Choose the most inclusive threshold reaching 90% calibration precision.
    threshold=next((i/200 for i in range(201) if (grade(cal,i/200)['precision'] or 0)>=.9),None)
    out=dict(artifact_sha256=hashlib.sha256((path/'assistant.zip').read_bytes()).hexdigest(),
             inventory=len(words),wire_count=len(angles)-stop,
             wire_cosine_p10_p50_p90=np.quantile(angles[stop:],[.1,.5,.9]).tolist(),
             cutoff=threshold,cal=grade(cal,threshold or 0),test=grade(test,threshold or 0),
             slices={k:grade(test[keep],threshold or 0) for k,keep in
                     [('in_user',test[:,2]>0),('absent_user',test[:,2]==0),('outside_book',test[:,3]==0)]},
             curve={str(t):grade(test,t) for t in [0,.05,.1,.15,.2,.25,.3,.35,.4,.45]})
    print(out,flush=True)
    if len(sys.argv)==1:
        np.save(base/'e34/angles.npy',np.array(angles[stop:]))
    (root/('angles'+('' if len(sys.argv)==1 else '-'+path.parent.name+'-'+path.name)+'.json')).write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':run()
