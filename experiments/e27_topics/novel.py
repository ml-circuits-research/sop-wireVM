"""Check subject-bearing predictions against the full source inventory, including user wires."""
from domain import domains,root,work
from probe import cases
from wirevm import corpus
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import csv,json,sys,pickle,hashlib,re
sys.path.insert(0,str(root.parent/'e25_point'))
from novelty import features,social

subjects={v.casefold() for _,_,v,*_ in cases()}
assert len(subjects)==80
keys=('wire','edge','circuit')
def collect(name):
    seen={k:set() for k in keys}
    digest=hashlib.sha256()
    count=Counter()
    for path in corpus.parts(name):
        with corpus.open_part(path) as f:
            block=f.read()
        digest.update(block)
        text=block.decode().splitlines()
        for line in text[1:]:
            # Quick rejection only. Include all splits, all roles and all escaped strings.
            if '\\' not in line and subjects.isdisjoint(line.casefold().split('""')):continue
            row=next(csv.reader([line]))
            if len(row)!=7:raise ValueError(name)
            c=corpus.multiline(row[-1])
            if not c:continue
            feat=features(c)
            for k in keys:seen[k].update(feat[k])
            count['parsed']+=1
    meta=next(csv.DictReader((corpus.folder(name)/'manifest.csv').read_text().splitlines()))
    assert digest.hexdigest()==meta['sha256']
    return seen,count
def build():
    names=json.loads((root.parent/'e16_transfer/train.json').read_text())['planned']+social+domains()
    assert len(names)==len(set(names))==164
    allseen={k:set() for k in keys}
    with ProcessPoolExecutor(5) as pool:
        for i,(seen,counts) in enumerate(pool.map(collect,names)):
            for k in keys:allseen[k].update(seen[k])
            if i%10==0:print(i,names[i],len(allseen['wire']),flush=True)
    with (work/'inventory.pkl').open('wb') as f:pickle.dump(allseen,f)
    print({k:len(v) for k,v in allseen.items()},flush=True)
if __name__=='__main__':build()
