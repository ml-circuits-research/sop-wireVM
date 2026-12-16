"""Single-sentence SODA coverage and shape counts, keeping complete dialogues within a split."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from spec import phrases,base,root
from mine import shape
from wirevm import corpus

codes={t:k for k,ts in phrases().items() for t in ts}
def scan(i):
    counts=Counter()
    pairs=[]
    shapes=Counter()
    for uid,split,ts in corpus.load(f'scale-soda-{i:04}'):
        if split!='train':
            continue
        for n,(left,right) in enumerate(zip(ts,ts[1:])):
            counts['reply']+=1
            if len(right['texts'])!=1:
                continue
            counts['single_sentence']+=1
            if right['text'] in codes:
                k=codes[right['text']]
                counts[k]+=1
                if len(left['texts'])==1 and left['circuits'][0] and right['circuits'][0]:
                    pairs.append((i,uid,n,left['text'],right['text'],k,shape(left['circuits'][0])))
            elif i>=120 and right['circuits'][0]:
                shapes[shape(right['circuits'][0])]+=1
    return counts,pairs,shapes.most_common(100)

if __name__=='__main__':
    stats={'train':Counter(),'held':Counter()}
    shapes=Counter()
    with ProcessPoolExecutor(8) as pool,(base/'pairs.jsonl').open('w') as f:
        for i,(counts,pairs,frequent) in enumerate(pool.map(scan,range(145))):
            stats['train' if i<120 else 'held'].update(counts)
            shapes.update(dict(frequent))
            for row in pairs:
                f.write(json.dumps(row)+'\n')
    print(stats,flush=True)
    (root/'soda.json').write_text(json.dumps(dict(counts=stats,uncovered_shapes=shapes.most_common(12)),indent=2)+'\n')
