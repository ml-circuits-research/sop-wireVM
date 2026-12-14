"""Train wireVSS on a fixed social and value mix. Compare labels without changing inference."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys

from wirevm import assistant, corpus, distribution
from wirevm.stream import batches
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/'e11_scale'))
from matched import train

def examples(codec,domain,explicit,source=None):
    result=[]
    ordinary=codec.prefer_copy
    for uid,split,ts in (corpus.load(domain) if source is None else source):
        if split!='train' or not all(all(t['circuits']) for t in ts):continue
        stats=Counter(items=1)
        if explicit and domain in ('practice-values','paired-recall'):
            # A single-token answer in this practice module is a requested literal.
            # Preserve normal copying for every other low-frequency token.
            values={t['text'] for t in ts if t['role']=='assistant' and len(t['text'].split())==1}
            codec.prefer_copy=lambda v:v in values or ordinary(v)
        else:
            codec.prefer_copy=ordinary
        for t in ts:
            target=t['role']=='assistant'
            for s in t['circuits']:
                stats['circuits']+=1
                n=1+s.count('\n')
                stats['wires']+=n
                if target:
                    stats['target_circuits']+=1
                    stats['target_wires']+=n
            stats['turn_ends']+=int(target)
        rows=list(codec.chunks(ts))
        stats['copies']+=sum(s>=0 for _,labels in rows for _,_,sources in labels for s in sources)
        stats['unknown_actions']+=sum(x==codec.ids[assistant.UNKNOWN] for _,labels in rows for _,ids,_ in labels for x in ids)
        result.append((uid,stats,rows))
    codec.prefer_copy=ordinary
    random.Random(229).shuffle(result)
    return result


def fit(models,codec,sets,tag,epochs,explicit):
    folder=root/tag
    folder.mkdir(exist_ok=True)
    work=models/'e13'/tag
    src=work/'vsa-scale-10'
    src.mkdir(exist_ok=True,parents=True)
    shutil.copy(models/'control/vsa-scale-10/assistant.zip',src/'assistant.zip')
    shutil.copy(models/'decoder-scale/decodeNL.zip',src/'decodeNL.zip')
    stats=Counter()
    samples=[]
    source={}
    for name,items in sets.items():
        counts=Counter()
        for _,row,ex in items:
            counts.update(row)
            samples.extend(ex)
        stats.update(counts)
        source[name]=dict(counts,digest=sha256(''.join(t[0] for t in items).encode()).hexdigest())
    rng=random.Random(37)
    rng.shuffle(samples)
    groups=list(batches(samples,rng,20))
    assert sum(len(g[1]) for g in groups)==stats['target_wires']+stats['target_circuits']+stats['turn_ends']
    print(tag,stats,flush=True)
    predictor=assistant.Assistant
    metadata=dict(stats,sources=source,base='pure-10',explicit=explicit)
    if tag.startswith('aligned-'):
        from alignment import Aligned,targets
        predictor=Aligned
        groups=[(*g,*targets(g,codec)) for g in groups]
        metadata.update(alignment_weight=.05,alignment_scale=12,aligned_turns=sum(len(g[5]) for g in groups))
        print('alignment labels',metadata['aligned_turns'],flush=True)
    log,bundle,out=train(10,work,codec,groups,metadata,epochs,predictor=predictor)
    log['distribution']=distribution.build(out,bundle)
    (folder/'train.json').write_text(json.dumps(log,indent=2)+'\n')
    subprocess.run([sys.executable,'browser/export.py',bundle,work/'browser.zip'],stdout=(folder/'browser.json').open('w'),check=True)
    print('exported',tag,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('--modes',nargs='+',default=['frequency','explicit'])
    ap.add_argument('--epochs',type=int,default=3)
    ap.add_argument('--extra',nargs='*',default=[])
    ap.add_argument('--limits',type=int,nargs='+',default=[0])
    args=ap.parse_args()
    codec,_,_=assistant.load(args.models/'control/vsa-scale-10')
    common={'social-practice':examples(codec,'social-practice',False)}
    extra={d:examples(codec,d,False) for d in args.extra}
    for mode in args.modes:
        explicit=mode!='frequency'
        fixed={**common,'practice-values':examples(codec,'practice-values',explicit)}
        for n in args.limits:
            chosen={k:(v[:n] if n else v) for k,v in extra.items()}
            tag=mode+(('-'+str(n or 'all')) if extra else '')
            fit(args.models,codec,{**fixed,**chosen},tag,args.epochs,explicit)
