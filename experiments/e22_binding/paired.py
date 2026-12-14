"""Paired confidence intervals for literal transfer, including a rarer-value breakdown."""
from pathlib import Path
import json,numpy as np
from harvest import data,root,frequency
from encode_pairs import literals
def compare(choices,target):
    masks={'all':np.ones(len(target),dtype=bool),'rare':np.array([any(frequency[w.casefold()]<1500 for w in z) for z in target])}
    report={}
    for group,mask in masks.items():
        n=int(mask.sum())
        index=np.random.default_rng(772).integers(0,n,(10000,n))
        rows={}
        hits={}
        for name,result in choices.items():
            correct=[any(w in pred and (group=='all' or frequency[w.casefold()]<1500) for w in z) for pred,z in zip(result,target,strict=True)]
            hits[name]=np.asarray(correct,dtype=int)[mask]
            rows[name]=int(hits[name].sum())
        pairs={}
        for epoch in ('1','3'):
            delta=hits['binding'+epoch]-hits['ordinary'+epoch]
            pairs[epoch]=dict(gain_pp=round(float(delta.mean()*100),2),gained=int((delta==1).sum()),lost=int((delta==-1).sum()),
                              bootstrap_95_pp=np.quantile(delta[index].mean(1)*100,[.025,.975]).round(2).tolist())
        report[group]=dict(n=n,hits=rows,changes=pairs)
    return report
if __name__=='__main__':
    metadata=json.loads((root/'transfer.json').read_text())
    choices={}
    for tag in metadata['models']:
        rows=json.loads((data/(tag+'.json')).read_text())
        choices[tag]=[literals(dict(circuits=r.get('output',[]))) for r in rows]
    probe=json.loads((data/'probe.json').read_text())
    result=compare(choices,[q['values'] for q in probe])
    assert result['all']['hits']=={k:v['shared'] for k,v in metadata['models'].items()}
    (root/'paired.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
