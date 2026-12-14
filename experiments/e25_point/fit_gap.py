"""Progress at fixed SODA pairs, matched by input and output positions."""
import sys,json,random,torch,hashlib
from collections import defaultdict,Counter
from panel import base,root,soda,positions
from likelihood import load,score,a
from wirevm.sop import parse
sys.path.insert(0,str(root.parent/'e16_transfer'))
from mine import eligible,panels,norm

def match(codec):
    held=panels()
    def literal(t):
        return {v for c in t['circuits'] for w in parse(c) for _,v in w.strings()}
    available=set(codec.vocab)
    def key(x,y):return positions(x),positions(y)
    path=base/'e16/selected.jsonl'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads((root.parent/'e16_transfer/selection.json').read_text())['sha256']
    train=defaultdict(list)
    seen=set()
    with path.open() as f:
        for line in f:
            x,y=json.loads(line)[-2:]
            assert eligible(x,y,held)
            seen.add(norm(x['text']))
            train[key(x,y)].append([x,y])
    rng=random.Random(23)
    for seq in train.values():rng.shuffle(seq)
    freq=Counter()
    for _,uid,ts in soda()[:1024]:
        for x,y in zip(ts,ts[1:]):
            q,t=norm(x['text']),norm(y['text'])
            if not eligible(x,y,held) or q in seen or freq[t]>=12:continue
            if literal(y)-available-literal(x):continue
            part=train[key(x,y)]
            if not part:continue
            seen.add(q);freq[t]+=1
            yield part.pop(),[dict(x,role='user'),dict(y,role='assistant')]

@torch.inference_mode()
def run(tags):
    torch.set_num_threads(1)
    data=None
    for tag in tags:
        codec,net=load(tag)
        if data is None:
            pairs=list(match(codec))
            data=[[next(codec.chunks(ts)) for ts in rows] for rows in zip(*pairs)]
            assert all(codec.ids[a.UNKNOWN] not in actions for side in data for _,labels in side for _,actions,_ in labels)
            ids=codec.ids
        assert codec.ids==ids
        result={'n':len(pairs),'metric':'point cosine loss' if tag.startswith('point') else 'action nll'}
        for split,side in zip(['train','calibration'],data):
            total=0
            for j in range(0,len(side),24):total+=score(net,codec,side[j:j+24]).sum(0)
            result[split]=float(total[0]/total[1])
        print(tag,result,flush=True)
        (root/(tag+'-fit.json')).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run(sys.argv[1:])
