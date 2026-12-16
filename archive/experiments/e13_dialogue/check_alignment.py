"""Compare packed auxiliary labels against an independent sum from saved SOP readings."""
import json
from pathlib import Path
import sys
import torch
from torch.nn import functional as F
from alignment import targets
from wirevm import corpus,assistant
from wirevm.sop import parse


def check(models):
    codec,_,_=assistant.load(models/'control/vsa-scale-10')
    tested=labels=0
    for name in ['practice-values','practice-continuity','social-practice']:
        count=0
        for _,split,ts in corpus.load(name):
            if split!='train':continue
            chunks=list(codec.chunks(ts))
            if len(chunks)!=1:continue
            batch=assistant.pack_batch(chunks,device='cpu')
            rows,cols,bundles=targets(batch,codec)
            expected=[]
            for t in ts:
                if t['role']!='assistant':continue
                wires=[w for c in t['circuits'] for w in parse(c)]
                if len(wires)+len(t['circuits'])<=2:continue
                lexical=[codec.point(torch.zeros(assistant.DIM).numpy(),[x for _,x in w.strings()])[-assistant.ATOM_DIM:] for w in wires]
                total=torch.stack([torch.as_tensor(v).half().float() for v in lexical]).sum(0)
                expected.append(F.normalize(total,dim=0))
            assert len(rows)==len(cols)==len(bundles)==len(expected)
            if expected:
                torch.testing.assert_close(bundles,torch.stack(expected),atol=1e-6,rtol=1e-5)
            tested+=1
            labels+=len(expected)
            count+=1
            if count>=128:break
    assert tested==384
    print(json.dumps(dict(dialogues=tested,labels=labels)))


if __name__=='__main__':check(Path(sys.argv[1]))
