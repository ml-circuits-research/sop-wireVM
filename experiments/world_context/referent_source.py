"""Count exact eligible training positions before constructing the next controlled arm."""
from collections import defaultdict,Counter
from hashlib import sha256
import json,gzip,csv
from pathlib import Path
from growth_source import available,ROOT,public,read,sha

folder=ROOT/'referents'
data=public.parent
inv=data/'editor-reference-inventories-v1'


def pairs():
    with gzip.open(inv/'extensions.csv.gz','rb') as f:
        stream=f.read()
    assert sha256(stream).hexdigest()==read(inv/'edition.json')['uncompressed_sha256']['extensions.csv.gz']
    links=defaultdict(dict)
    for r in csv.DictReader(stream.decode().splitlines()):
        links[r['recipe_sha256']][r['turn']]=r
    assert len(links)==13386
    paired={}
    for line in (ROOT/'boards-v1/requests.jsonl').read_bytes().splitlines():
        g=json.loads(line)
        paired[g[0]['source'],g[0]['session']]=sha256(line).hexdigest()
    indices,allowed=available()
    offset=0
    with gzip.open(ROOT/'train.jsonl.gz','rb') as f,gzip.open(public/'assignments.csv.gz','rt') as table:
        for raw,r in zip(f,csv.DictReader(table),strict=True):
            n=int(r['supervised'])
            items=indices[offset:offset+n]
            offset+=n
            if not r['source'].startswith('talk-') or not any(i in allowed for i in items):continue
            key=sha256(raw.rstrip(b'\n')).hexdigest()
            mode='inventory' if key in links else 'board' if (r['source'],r['session']) in paired else None
            if not mode:continue
            group=json.loads(raw)
            assert all(o['split']=='train' and o['session']==r['session'] and o['source']==r['source'] for o in group)
            eligible=[t for t in group if t['example']!='context']
            assert len(eligible)==n
            if mode=='board':
                if any('tool.draw-' in t['calls'] for t in group):continue
                if key!=paired[r['source'],r['session']]:continue
            ids={q['turn']:int(i) for q,i in zip(eligible,items,strict=True) if i in allowed}
            yield dict(kind=mode,digest=key,group=group,ids=ids,rows=links.get(key,{}))
    assert offset==len(indices)==864502


if __name__=='__main__':
    rows=list(pairs())
    print(len(rows),Counter(r['kind'] for r in rows for _ in r['ids']))
    print(Counter(r['group'][0]['source'] for r in rows for _ in r['ids']))
    folder.mkdir(exist_ok=True)
    (folder/'mapped.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
    boards=data/'editor-board-histories-v1'
    old=read(public/'edition.json')
    for m in (inv,boards):
        meta=read(m/'edition.json')
        assert meta['source']==sha(public/'edition.json') and meta['split']=='train'
        for k,v in meta['code'].items():assert sha(Path(__file__).with_name(k))==v
        for k,v in meta['uncompressed_sha256'].items():
            assert sha256(gzip.decompress((m/k).read_bytes())).hexdigest()==v
    with gzip.open(boards/'targets.csv.gz','rt') as f:
        targets=defaultdict(dict)
        for t in csv.DictReader(f):targets[t['recipe_sha256']][t['turn']]=t
    with gzip.open(boards/'edits.csv.gz','rt') as f:
        scenes=defaultdict(list)
        for t in csv.DictReader(f):
            assert len(scenes[t['board']])==int(t['ordinal'])
            scenes[t['board']].append(t)
    assert len(targets)==1600 and len(scenes)==128
    stamps={}
    with gzip.open(inv/'prefixes.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            assert stamps.setdefault(r['history'],r['history_sha256'])==r['history_sha256']
    assert len(stamps)==512
    (folder/'prefixes.json').write_text(json.dumps(dict(boards=scenes,targets=targets,stamps=stamps)))
