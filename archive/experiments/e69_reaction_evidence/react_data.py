"""Re-index real training turns. The learned table never consumes a response as input."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv,gzip,hashlib,io,json,os
import numpy as np
from wirevm import corpus,parse
from wirevm.tools import intent
from experiments.e37_planning.export import publish
from experiments.e51_moves import mine
from examples import norm,exclude
from baseline import ROOT,WORK,held
from emotions import comments
from compare import soda
from cases import moods

with (ROOT.parent/'e61_tone/tone.csv').open() as f:
    TONES={k:r['class'] for r in csv.DictReader(f) for k in r['families'].split()}
LABELS=['other',*sorted(TONES)]
SODA=mine.WORK
HEADER=['module','uid','turn','opening_family']


def prior_inputs(i):
    prompts=[]
    for uid,_,ts in corpus.load(f'scale-soda-{i:04}'):
        for j in diagnostic[i].get(uid,()):
            prompts.append(norm(ts[j]['text']))
        if uid in previous:
            prompts.extend(norm(t['text']) for t in ts if t['role']==ts[0]['role'])
    return prompts


def blocked():
    global diagnostic,previous
    diagnostic=defaultdict(lambda:defaultdict(list))
    for i,uid,n,_,_ in held():
        diagnostic[i][uid].append(n)
    previous=set()
    for name in ['e63_support','e66_reactions']:
        with (ROOT.parent/name/'long-sources.csv').open() as f:
            previous.update(r['uid'] for r in csv.DictReader(f))
    items=exclude()
    items.update(norm(x['text']) for _,_,x,_ in soda())
    for s in ['dev','test']:
        items.update(norm(t) for _,t,_ in comments(s))
    items.update(norm(t) for _,t,_ in moods('test'))
    with (ROOT.parent/'e57_affect/contrasts.csv').open() as f:
        items.update(norm(r['text']) for r in csv.DictReader(f))
    with (ROOT.parent/'e53_chat/current-probes.csv').open() as f:
        items.update(norm(r['prompt']) for r in csv.DictReader(f))
    with ProcessPoolExecutor(8) as pool:
        for prompts in pool.map(prior_inputs,range(120,145)):
            items.update(prompts)
    return items


def select():
    block=blocked()
    with mine.BANK.open() as f:
        groups={norm(r['text']):r['family'] for r in csv.DictReader(f) if r['source']=='soda'}
    counts=Counter()
    report=dict(exclusions=len(block))
    for name,modules in [('validation',range(110,120)),('train',range(110))]:
        stats=Counter()
        seen=set()
        labels=Counter()
        positions=[]
        prompts=set()
        digest=hashlib.sha256()
        for i in modules:
            with gzip.open(WORK/f'{i:03}.jsonl.gz','wt') as out:
                for mod,uid,n,act,text,prev,opening,sops in mine.read(f'scale-soda-{i:04}'):
                    assert mod==f'scale-soda-{i:04}' and groups[norm(opening)]==act
                    counts[act]+=1
                    stats['rows']+=1
                    prompt=norm(text)
                    label=act if act in TONES else 'other'
                    if prompt in block:
                        stats['excluded']+=1
                        continue
                    if (prompt,label) in seen:
                        stats['duplicates']+=1
                        continue
                    prompts.add(prompt)
                    seen.add((prompt,label))
                    positions.append([i,uid,n,act])
                    labels[label]+=1
                    line=json.dumps([label,json.loads(sops)],separators=(',',':'))+'\n'
                    digest.update(line.encode())
                    out.write(line)
        assert not (prompts & block)
        block.update(prompts)
        stats['positions']=len(positions)
        stats['prompts']=len(prompts)
        stats['conversations']=len({r[1] for r in positions})
        manifest=publish(f'toolVSS/soda-reactions-{name}-v1',HEADER,positions)
        report[name]=dict(stats=stats,labels=labels,input_sha256=digest.hexdigest(),manifest_sha256=manifest)
        print(name,report[name],flush=True)
    assert dict(counts)==json.loads((mine.ROOT/'mined.json').read_text())['soda']
    (ROOT/'source.json').write_text(json.dumps(report,indent=2)+'\n')


def inputs(i):
    with gzip.open(WORK/f'{i:03}.jsonl.gz','rt') as f:
        for line in f:
            label,sops=json.loads(line)
            yield label,[parse(g) for g in sops]


def encode(i):
    ids=[]
    lengths=[]
    labels=[]
    for label,sentences in inputs(i):
        features=intent.features(sentences)
        ids.extend(features)
        lengths.append(len(features))
        labels.append(LABELS.index(label))
    np.savez(WORK/f'{i:03}.npz',features=np.asarray(ids,dtype=np.uint64),
             lengths=np.asarray(lengths,dtype=np.int32),labels=np.asarray(labels,dtype=np.int32))
    return len(labels)


def encode_all():
    with ProcessPoolExecutor(10) as pool:
        print('encoded',sum(pool.map(encode,range(110))),flush=True)


if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    select()
    encode_all()
