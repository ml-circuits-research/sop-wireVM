"""Descriptive overlap with training, using saved development scores only."""
from audit import ROOT,OUT,load,classify,digest,save
from evaluate import tests
from collections import Counter
import numpy as np
import json

def main():
    meta,cfg,d=load()
    _,first,_,groups=classify(cfg,d)
    dev=np.flatnonzero(d['dev'])
    shapes=np.fromfile(OUT/'overlap.u32','<u4')
    assert len(shapes)==len(d['dev'])
    rows=[r for _,batch in tests('typed','dev') for session in batch for r in session if r.get('example')!='context']
    report={}
    for model in ['toolVSS','wireVSS']:
        scores=Counter()
        source=ROOT/(model+'-own.jsonl')
        with source.open() as saved:
            for row,i,line in zip(rows,dev,saved,strict=True):
                item=json.loads(line)
                assert all(row[k]==item[k] for k in ['session','source','text','turn'])
                assert item['gold_calls'][0]['type']==cfg['catalog']['ops'][d['gold'][first[i],2]]
                domain=next(k for k in ('drawing','catalogue','structured_dialogue','supplements') if groups[k][i])
                assert item['domain']==dict(drawing='draw',catalogue='dialog',structured_dialogue='dialog',supplements='supplement')[domain]
                seen='same_pattern' if shapes[i]==2 else 'other'
                scores[domain,seen,'count']+=1
                scores[domain,seen,'strict']+=item['ok']
        report[model]={'trace':digest(source),'groups':{k:{seen:{key:scores[k,seen,key] for key in ('count','strict')}
            for seen in ['same_pattern','other']} for k in ['drawing','catalogue','structured_dialogue','supplements']}}
    save(OUT/'strata.json',report)

if __name__=='__main__':main()
