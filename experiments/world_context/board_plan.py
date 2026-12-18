"""Build connected boards using actual named training edits. No text is rewritten."""
from collections import defaultdict
import json,random
from board_source import dest


def schedule(k,nodes,edges,attrs):
    rng=random.Random(f'boards-v1/{k}')
    # Choose a connected seed, then alternately extend it and add cross-links.
    # Two state wires per object, 50 objects pass the 100-wire mark.
    total=rng.randint(50,80)
    n=rng.randint(18,(total+1)//2)
    links=[(a,b) for a,b in edges if a in nodes and b in nodes and a!=b]
    rng.shuffle(links)
    labels=set()
    present=set()
    available=[]
    result=[]
    def introduce(x):
        result.append(rng.choice(nodes[x]))
        labels.add(x)
        available.extend(attrs[x])
    def style():
        if available:
            result.append(available.pop(rng.randrange(len(available))))
    def join(pair):
        for x in pair:
            if x not in labels:introduce(x)
        result.append(rng.choice(edges[pair]))
        present.add(pair)
    join(links.pop())
    while len(labels)<n:
        options=[link for link in links if (link[0] in labels)!=(link[1] in labels)]
        join(rng.choice(options))
        if rng.getrandbits(1):style()
    options=[link for link in links if set(link)<=labels and link not in present]
    while len(labels)+len(present)<total:
        join(options.pop())
        if rng.getrandbits(1):style()
    assert len(labels)==n and len(present)==total-n
    return result


if __name__=='__main__':
    nodes,edges,attrs=defaultdict(list),defaultdict(list),defaultdict(list)
    for shard in range(4):
        for line in (dest/f'edits-{shard}.jsonl').read_text().splitlines():
            edit=json.loads(line)
            row=edit['labels']
            if 'name' in row:nodes[row['name']].append(edit)
            elif 'from' in row:edges[row['from'],row['to']].append(edit)
            else:attrs[row['target']].append(edit)
    assert sum(map(len,nodes.values()))==10263
    assert sum(map(len,edges.values()))==4142
    assert sum(map(len,attrs.values()))==15688
    sequences=[schedule(k,nodes,edges,attrs) for k in range(128)]
    (dest/'plans.json').write_text(json.dumps(sequences))
