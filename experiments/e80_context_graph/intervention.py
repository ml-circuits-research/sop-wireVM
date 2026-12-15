"""Keep the last question, document, history length and learned network unchanged."""
from collections import defaultdict
import json
import numpy as np
import torch
from data_coqa import HERE,rows
from memory_data import inputs
from evaluate_map import score,restore,read,render,pair,DEVICE
from wirevm.tools.evidence_map import best_span
from experiments.e37_planning.export import publish


@torch.inference_mode()
def replay(net,row,i,ds,original):
    questions=row['questions']
    story=row['story']
    n=len(questions)
    doc,spans,q=inputs(story,questions)
    candidates=[ds[(i+k)%len(ds)] for k in range(1,len(ds))
                if ds[(i+k)%len(ds)]['source']==row['source'] and ds[(i+k)%len(ds)]['story']!=story]
    prompts=[]
    indices=[]
    for j in range(1,n):
        donor=next((x for x in candidates if len(x['questions'])>=j),None)
        if not donor:
            continue
        # Only the local word ID can differ between the two encodings of the
        # final question. It matches the same literal positions in the source.
        _,_,alt=inputs(story,donor['questions'][:j]+[questions[j]])
        prompts.extend([q[:j+1],q[:j][::-1]+[q[j]],alt])
        indices.extend([j]*3)
    if not indices:
        return []
    width=max(len(s) for p in prompts for s in p)
    a=np.zeros((len(indices),n,width,doc.shape[1]),dtype=np.int32)
    for k,p in enumerate(prompts):
        for j,arr in enumerate(p):
            a[k,j,:len(arr)]=arr
    inputs_doc=torch.as_tensor(doc,device=DEVICE).unsqueeze(0)
    output=[]
    for start in range(0,len(indices),8):
        qbatch=torch.as_tensor(a[start:start+8],device=DEVICE)
        m=len(qbatch)
        acts,bounds,support=net(inputs_doc.expand(m,-1,-1),qbatch,True,False)
        idx=torch.as_tensor(indices[start:start+m],device=DEVICE)
        b=torch.arange(m,device=DEVICE)
        lo,hi=best_span(bounds[b,idx])
        output.extend(torch.stack([acts[b,idx].argmax(-1),lo,hi,support[-1,b,idx].argmax(-1)],-1).tolist())
    result=[]
    for k in range(0,len(output),3):
        j=indices[k]
        base,back,other=output[k:k+3]
        assert base==original[j],(i,j,original[j],base)
        gold=row['answers']['input_text'][j]
        result.append((i,j,*(score(render(story,spans,p),gold)[0] for p in (base,back,other))))
    return result


def main():
    net=restore('history')
    ds=rows('validation')
    original=read('history')
    ledger=[]
    for i,row in enumerate(ds):
        ledger.extend(replay(net,row,i,ds,original[i]))
    report=dict(excluded=sum(len(x['questions'])-1 for x in ds)-len(ledger))
    for name,idx,first in [('other',4,1),('reverse',3,2)]:
        conv=defaultdict(list)
        for r in ledger:
            if r[1]>=first:
                conv[r[0]].append((r[2],r[idx]))
        a,b=np.asarray([np.mean(group,axis=0) for group in conv.values()]).T
        report[name]=dict(turns=sum(map(len,conv.values())),dialogs=len(conv),actual=float(a.mean()),
                          replacement=float(b.mean()),difference=pair(a,b))
    report['manifest']=publish('toolVSS/evidence-order-v1',['doc','turn','actual','reverse','other'],
                             [(i,j,round(a,8),round(b,8),round(c,8)) for i,j,a,b,c in ledger])
    (HERE/'intervention.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    main()
