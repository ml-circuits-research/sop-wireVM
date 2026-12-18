"""Publish a reversible extension of the short reference sessions with verified effects."""
import csv,gzip,json
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from heapq import merge
from inventory_source import dest,base,sha,read
from growth_data import write_table
from metrics import OUT,save


def shard(k):
    with gzip.open(dest/f'sessions-{k}.gz','rb') as f, (dest/f'replay-{k}.jsonl').open() as trace:
        for i,(line,check) in enumerate(zip(f,trace,strict=True)):
            digest,history,steps,reason=json.loads(check)
            assert sha256(line.rstrip(b'\n')).hexdigest()==digest
            yield 8*i+k,json.loads(line),history,steps,reason,digest


def build():
    prefixes=[]
    refs=[]
    pool=list(map(json.loads,(dest/'donors.jsonl').read_bytes().splitlines()))
    proof=[]
    for k in range(0,512,128):
        with (dest/f'histories-{k}.jsonl').open() as f:
            for h in map(json.loads,f):
                assert len(proof)==h['k'] and sha256(h['snapshot'].encode()).hexdigest()==h['sha256']
                proof.append(h['sha256'])
                for t,j in enumerate(h['ids']):
                    d=pool[j]
                    assert d['split']=='train' and d['turn']=='0'
                    prefixes.append([h['k'],t,d['source'],d['session'],h['sha256']])
    assert len(set(proof))==512
    index=defaultdict(Counter)
    seen=set();sessions=set();accepted=set()
    texts=defaultdict(set)
    reasons=Counter()
    for pos,r in enumerate(merge(*(shard(k) for k in range(8)),key=lambda x:x[0])):
        i,group,h,steps,reason,digest=r
        src=group[0]['source']
        sid=group[0]['session']
        assert i==pos and digest not in seen and 0<=h<512
        assert all(x['source']==src and x['session']==sid and x['split']=='train' for x in group)
        seen.add(digest)
        sessions.add((src,sid))
        if not reason:accepted.add((src,sid))
        supervised=[x for x in group if x['example']!='context']
        assert len(steps)==(0 if reason else len(supervised)) and supervised
        reasons[reason or 'unchanged meaning']+=1
        for r0 in supervised:
            tags=['all',src]
            calls=r0['calls'].split()
            if 'tool.dialog-pick' in calls:tags.append('operation/pick')
            if 'tool.dialog-resolve' in calls:
                tags.append('operation/resolve')
                if 'tool.dialog-correct' in calls:tags.append('operation/correct-pronoun')
            for tag in tags:
                c=index[tag]
                c['eligible']+=1
                if not reason:
                    c['added']+=1
                    texts[tag].add(' '.join(r0['text'].casefold().split()))
        for q,(turn,wires,length,n) in zip(supervised if steps else [],steps,strict=True):
            assert turn>=10 and 100<wires<length<=256 and n>1
            refs.append([src,sid,q['turn'],digest,h,turn,wires,length,n])
    assert len(seen)==25699 and index['all']['eligible']==111864 and len(refs)==index['all']['added']
    output=dest/'editor-reference-inventories-v1'
    output.mkdir(exist_ok=True)
    sums={'prefixes.csv.gz':write_table(output,'prefixes.csv.gz',
        ('history','ordinal','source','session','history_sha256'),prefixes),
          'extensions.csv.gz':write_table(output,'extensions.csv.gz',
        ('source','session','turn','recipe_sha256','history','prior_turns','wires','positions','decisions'),refs)}
    stats=[dict(case=tag,eligible=c['eligible'],added=c['added'],texts=len(texts[tag]))
           for tag,c in sorted(index.items())]
    save('inventory.csv',stats)
    manifest=dict(split='train',source=sha(base/'edition.json'),base=read(base/'edition.json')['base'],
        uncompressed_sha256=sums,histories=len(proof),prefix_steps=len(prefixes),
        eligible_recipes=len(seen),eligible_sessions=len(sessions),accepted_sessions=len(accepted),outcomes=reasons,sources=stats,
        code={k:sha(Path(__file__).with_name(k)) for k in ('inventory_source.py','inventory.mjs',
            'inventory_data.py','growth_data.py','history.mjs','pair.mjs','catalogue.mjs')})
    (output/'edition.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(reasons,[s for s in stats if s['case']=='all' or '/' in s['case']])


if __name__=='__main__':
    build()
