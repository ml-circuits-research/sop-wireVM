"""Resample entire dialogues. A dialogue can contain several identifiable result references."""
import argparse
import json
import numpy as np
from identify import HERE, q, rows_from, TEST_FIELDS

PAIRS=(('user_semantic','prior_semantic'),('system_semantic','user_semantic'),
       ('user_ordered','first'),('user_ordered','ordered_reverse'))


def estimates(rows):
    ids,ix=np.unique([r['dialogue'] for r in rows],return_inverse=True)
    def hit(r,k):
        return int((r[k] if k!='first' else 0)==r['target'])
    deltas=np.array([[hit(r,a)-hit(r,b) for a,b in PAIRS] for r in rows])
    sums=np.zeros((len(ids),1+len(PAIRS)),int)
    np.add.at(sums,ix,np.column_stack((np.ones(len(rows),int),deltas)))
    rng=np.random.default_rng(731)
    samples=[]
    for _ in range(100):
        x=sums[rng.integers(0,len(sums),size=(100,len(sums)))].sum(1)
        samples.append(x[:,1:]/x[:,:1])
    interval=np.percentile(np.concatenate(samples),[2.5,97.5],axis=0)
    changes=np.vstack((deltas.mean(0),interval)).T*100
    return dict(dialogues=len(ids),links=len(rows),pp={a+'-'+b:np.round(c,4).tolist()
                    for (a,b),c in zip(PAIRS,changes,strict=True)})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    check=parser.parse_args().verify
    path=HERE/'intervals.json'
    obj={}
    for split in ('dev','test'):
        rows=rows_from('result-links-'+split,q.load(HERE/(split+'-links.json'))['manifest'],TEST_FIELDS)
        obj[split]=dict(all=estimates(rows),no_literal=estimates([r for r in rows if not r['user_literal']]),
                        with_literal=estimates([r for r in rows if r['user_literal']]))
        print(split,obj[split]['all'])
    if check:
        assert obj==q.load(path)
    else:
        path.write_text(json.dumps(obj,indent=2)+'\n')
