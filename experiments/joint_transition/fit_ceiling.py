"""How much of the available training space did the frozen heads actually use?"""
from collections import Counter
import json
import numpy as np
import torch

from learn_transition import ARMS,HERE,fitted,arrays,tensors
from targets import q,rows_from,TAG,HEAD


def totals(success,idx):
    return int((np.bincount(idx,weights=~success)==0).sum())


@torch.inference_mode()
def analyse():
    inputs,labels = arrays('train')
    _,x,mask = tensors(inputs)
    rows = rows_from(TAG,q.load(HERE/'targets.json')['manifest'],HEAD)
    y = np.array([r['target'] for r in rows])
    assert np.array_equal(y,[t for _,lst in labels for t in lst])
    group = np.repeat(np.arange(len(labels)),[len(lst) for _,lst in labels])
    ready = np.array([bool(r['complete_mask']) for r in rows])
    unavailable = y==1
    result = dict(dialogues=len(labels),decisions=len(y),
                  missing_with_competitor=int((unavailable & ready).sum()),
                  missing_without_competitor=int((unavailable & ~ready).sum()),
                  possible=totals(~unavailable,group),
                  missing_calls_per_path=Counter(np.bincount(group[unavailable],minlength=len(labels)).tolist()))
    for name,model in zip(ARMS[1:],fitted(),strict=True):
        pick = torch.cat([model.choose(model(x[b],mask[b])) for b in torch.arange(len(x)).split(512)]).numpy()
        correct = (pick==y) & (y>=2)
        success = correct | ((pick<2) & (y==0))
        result[name] = dict(exact=int(correct.sum()),wrong=int(((pick>=2) & ~correct).sum()),
                            strict=totals(success,group),extra=int(((pick>=2)&(y==0)).sum()),
                            chosen_when_missing=int(((pick>=2)&unavailable).sum()))
    return result


if __name__=='__main__':
    torch.set_num_threads(1)
    report = analyse()
    print(report)
    (HERE/'fit_ceiling.json').write_text(json.dumps(report,indent=2)+'\n')
