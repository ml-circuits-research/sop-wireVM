"""Check every review against the generated prompts and replies before counting verdicts."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

root=Path(__file__).parent


def review(folder, panel):
    path=folder/(panel+'-review.csv')
    replies=json.loads((folder/(panel+'.json')).read_text())['replies']
    counts=Counter()
    with path.open() as src:
        for r,label in zip(replies,csv.DictReader(src),strict=True):
            digest=hashlib.sha256((r['user']+'\n'+r['reply']).encode()).hexdigest()
            if digest!=label['sha256'] or any(r[k]!=label[k] for k in ['session','turn']):
                raise ValueError('changed response '+str(path))
            if label['verdict'] not in ['useful','partial','wrong','abstain']:
                raise ValueError('unrecognized verdict')
            counts[label['verdict']]+=1
    return counts


if __name__=='__main__':
    result={}
    for path in sorted(root.glob('*/*-review.csv')):
        name=path.name.removesuffix('-review.csv')
        result.setdefault(path.parent.name,{})[name]=review(path.parent,name)
    print(json.dumps(result,indent=2))
