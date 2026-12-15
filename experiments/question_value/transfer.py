"""Post-score diagnostic. Compare orderings across and within identical proposed roles."""
import json
from collections import Counter,defaultdict
import numpy as np
import torch

from fit_value import QuestionValue,packed,fit_data
from score_value import HERE,OUT,load,HEAD,rows_from


def wins(y,v):
    # Compare every positive with every negative. Ties have weight one half.
    a,b = v[y],np.sort(v[~y])
    return len(a)*len(b),int(np.searchsorted(b,a,'left').sum()+np.searchsorted(b,a,'right').sum())


def rates(n,w):
    return dict(pairs=int(n),auc=round(.5*w/n,5) if n else None)


def measure(x,y,coords,net):
    scores = net(torch.from_numpy(x)).sigmoid().numpy()
    product = x[:,0]*(1-x[:,3])*x[:,7]
    groups = defaultdict(list)
    for i,key in enumerate(coords):
        groups[key].append(i)
    report = dict(candidates=len(y),hits=int(y.sum()),proposed_roles=len(groups))
    for name,s in [('product',product),('learned',scores)]:
        n,w = wins(y,s)
        nn,ww = np.sum([wins(y[idx],s[idx]) for idx in groups.values()],axis=0)
        accepted = Counter(coords[i] for i in np.flatnonzero((s>=.5)&y))
        counts = sorted(accepted.values(),reverse=True)
        report[name] = dict(overall=rates(n,w),within=rates(nn,ww),between=rates(n-nn,w-ww),
                          median_correct=round(float(np.median(s[y])),5),
                          accepted_correct=sum(counts),active_roles=len(counts),
                          top_three=sum(counts[:3]))
    return report


@torch.inference_mode()
def estimate():
    from parents import corpus,Catalog
    net = QuestionValue.load(OUT/'question-value.npz')
    results = {}
    for split in ('train','dev','test'):
        _,z = packed(split)
        ids = np.flatnonzero(z['role'][:,0]>=0)
        coord = list(zip(z['method'][ids,0],z['role'][ids,0]))
        if split=='train':
            # Reconstruct full-catalog hits for the examples used to fit the verifier.
            data,y,counts = fit_data()
            assert counts[0]==len(ids)
            schema,ds = corpus('train')
            lib = Catalog(schema)
            meta = load(HERE/'train.json')
            removed = []
            for _,turns in ds:
                j,call = next((j,c) for j,(_,c) in enumerate(turns) if c)
                removed.extend([1+meta['services'].index(call[0][0])]*((j+1)//2))
            valid = np.stack((z['role'][:,0]>=0,z['role'][np.arange(len(removed)),removed]>=0),axis=1)
            full = ~np.indices(valid.shape)[1][valid].astype(bool)
            assert np.array_equal(data[full],z['signals'][ids,0])
            right = y[full]==1
        else:
            digest = load(HERE/'results.json')['results'][split]['manifest']
            rows = rows_from('question-value-'+split,digest,HEAD)
            right = np.array([bool(rows[i]['goal']==m and rows[i]['new']&(1<<int(r)))
                              for i,(m,r) in zip(ids,coord,strict=True)])
        results[split] = measure(z['signals'][ids,0],right,coord,net)
    return results


if __name__=='__main__':
    report = estimate()
    print(report,flush=True)
    (HERE/'transfer.json').write_text(json.dumps(report,indent=2)+'\n')
