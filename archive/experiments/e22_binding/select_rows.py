"""Keep only patterns used with multiple distinct values in the training corpus."""
import json,time,random
from collections import Counter,defaultdict
from hashlib import sha256
from harvest import names,data,root
def run():
    groups=defaultdict(dict)
    with (data/'counts.json').open() as f:expected=json.load(f)
    for name in names:
        with (data/(name+'.jsonl')).open('rb') as f:
            for j,line in enumerate(f,1):
                uid,i,key,words=json.loads(line.split(b',[{',1)[0]+b']')
                groups[key].setdefault(tuple(words),(name,j))
            assert j==expected[name]
    counts=Counter({k:len(v) for k,v in groups.items()})
    for n in (1,2,4,8,16,32,64):
        print(n,sum(v>=n for v in counts.values()),sum(v for v in counts.values() if v>=n),flush=True)
    print(counts.most_common(30),flush=True)
    rng=random.Random(71)
    selected=set()
    for group in groups.values():
        if len(group)>=4:selected.update(rng.sample(list(group.values()),min(len(group),128)))
    digest=sha256()
    with (data/'chosen.jsonl').open('wb') as out:
        for name in names:
            with (data/(name+'.jsonl')).open('rb') as f:
                for j,line in enumerate(f,1):
                    if (name,j) in selected:
                        out.write(line)
                        digest.update(line)
    result=dict(shards=expected,total=sum(expected.values()),keys=len(groups),productive=sum(v>=4 for v in counts.values()),selected=len(selected),sha256=digest.hexdigest())
    (root/'selection.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run()
