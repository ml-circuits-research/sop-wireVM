"""Oracle lexical candidate coverage for pointVSA, without changing the decoder or retraining."""
from collections import defaultdict
from pathlib import Path
import json
import sys
import numpy as np
import torch

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent/'e25_point'))
from panel import soda,base
from wirevm.point import load_predictor
from wirevm.sop import STR
from wirevm.compose import Compose
from wirevm.decode_vsa import Prefix


def report(ranks):
    return dict(n=len(ranks), hits={str(k):int(np.sum(np.array(ranks)<=k)) for k in (1,2,5,10,50)})


@torch.inference_mode()
def main():
    assert not torch.cuda.is_available()
    torch.set_num_threads(2)
    path=base/'models/e29/point12/8'
    codec,net,_=load_predictor(path)
    enc=codec.enc
    decoder=Compose(enc,net,codec.vocab,max_wires=48)
    rows=soda()[1536:1792]
    ranks=defaultdict(list)
    for start in range(0,len(rows),16):
        groups=[list(codec.rows(ts[:4])) for _,_,ts in rows[start:start+16]]
        x=np.zeros((len(groups), max(map(len,groups)),2432),'f')
        for i,g in enumerate(groups):
            x[i,:len(g)]=[r[0] for r in g]
        pred=net.project(net.encode(torch.from_numpy(x))).numpy()
        for i,g in enumerate(groups):
            source=set()
            queries=[]
            for j,(_,src,labels) in enumerate(g):
                if src:
                    source.update(src)
                if not labels or labels[0][0]!='type':
                    prefix=Prefix(enc,48)
                    continue
                p=pred[i,j-1]
                name=labels[0][1]
                fields=[(k[2],*v) for k,v in zip(labels[1:-1:2],labels[2:-1:2],strict=True)]
                shape=decoder.structure(p,prefix)==(name,[k for k,_,_ in fields])
                for slot,(key,kind,v) in enumerate(fields):
                    if kind==STR:
                        queries.append((p*enc.tag(name,slot,key),v,source.copy(),j,shape))
                slots=tuple(fields)
                prefix.append(name,slots,prefix.candidate(name,slots))
            if not queries:
                continue
            top=(torch.from_numpy(np.stack([q[0] for q in queries]))@decoder.matrix.T).topk(50)
            wires=defaultdict(list)
            turns=defaultdict(list)
            for (q,v,seen,j,shape),indices,scores in zip(queries,top.indices.tolist(),top.values.tolist(),strict=True):
                best=[(s,decoder.values[k]) for k,s in zip(indices,scores,strict=True)]
                best.extend((float(q@enc.value_code(STR,t)),t) for t in seen if t not in codec.vocab)
                ranked=[t for _,t in sorted(best,reverse=True)[:50]]
                rank=ranked.index(v)+1 if v in ranked else 51
                ranks['literal'].append(rank)
                ranks['seen_in_user' if v in seen else 'absent_user'].append(rank)
                wires[j].append(rank)
                turns[j].append(rank if shape else 51)
            ranks['all_literals_on_wire'].extend(map(max,wires.values()))
            ranks['same_shape_and_all_literals'].extend(map(max,turns.values()))
    result={k:report(v) for k,v in ranks.items()}
    assert result['literal']['n']==7142 and result['literal']['hits']['1']==1940
    print(result)
    (root/'point-candidates.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
