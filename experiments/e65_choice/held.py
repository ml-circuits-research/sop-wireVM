"""Freeze a de-duplicated, auditable action diagnostic on held SODA modules."""
import csv,gzip,hashlib,json
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from wirevm import corpus
from data import ROOT,WORK
from examples import norm,exclude,BANK
from fit import archive_examples
from measure import signature,prior


def digest(t):
    return hashlib.sha256(t.encode()).hexdigest()


def inputs(i):
    mod=f'scale-soda-{i:04}'
    found={}
    for uid,_,ts in corpus.load(mod):
        for j in positions[mod].get(uid,()):
            found[uid,j]=norm(ts[j]['text'])
    return list(found.values())


def scan(i):
    rows=[]
    c=Counter()
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        if uid in prior_panels:
            continue
        for j,(x,y) in enumerate(zip(ts,ts[1:])):
            if x['role']==y['role'] or not all(x['circuits']) or not y['circuits'][0]:
                continue
            target=labels.get(y['texts'][0])
            if not target:
                continue
            c['bank_opening']+=1
            key=norm(x['text'])
            if not key or key in blocked or signature(x['circuits']) in seen:
                c['blocked']+=1
                continue
            token=digest(f'e65/{i}/{uid}/{j}')
            rows.append((token,i,uid,j,digest(key),target,x['circuits']))
    return rows,c


if __name__=='__main__':
    positions=defaultdict(lambda:defaultdict(set))
    for name in ['social','persona']:
        for row in archive_examples(name):
            if row['source'].startswith('scale-soda-'):
                positions[row['source']][row['id']].add(int(row['turn']))
    expected=sum(len(s) for mod in positions.values() for s in mod.values())
    blocked=exclude()
    with ProcessPoolExecutor(10) as pool:
        original=[k for batch in pool.map(inputs,range(120)) for k in batch]
    assert len(original)==expected
    blocked.update(original)
    seen=prior()
    print('training positions',expected,len(blocked),flush=True)
    prior_panels=set()
    for name in ['e58_replies/panel.csv','e63_support/long-sources.csv']:
        with (ROOT.parent/name).open() as f:
            prior_panels.update(r['uid'] for r in csv.DictReader(f))
    with BANK.open() as f:
        labels={r['text']:r['group'] for r in csv.DictReader(f) if ' || ' not in r['circuits']}
    counts=Counter()
    rows=[]
    with ProcessPoolExecutor(10) as pool:
        for batch,c in pool.map(scan,range(120,145)):
            rows.extend(batch)
            counts.update(c)
    groups=Counter()
    used=set()
    selected=[]
    for token,i,uid,j,key,target,circuits in sorted(rows):
        if key in used:
            continue
        used.add(key)
        if groups[target]>=500:
            continue
        groups[target]+=1
        selected.append([i,uid,j,target,circuits])
    raw=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in selected).encode()
    out=ROOT/'held.json'
    summary=dict(counts=counts,training_positions=expected,distinct=len(used),selected=len(selected),
                 families=groups,sha256=digest(raw.decode()))
    if out.exists() and json.loads(out.read_text())!=summary:
        raise ValueError('refuse to change the frozen panel')
    (WORK/'held.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    out.write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
