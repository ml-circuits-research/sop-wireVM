"""Compare nested dialogue pairs with the same E13 start and fixed rehearsal set."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
from wirevm import assistant, corpus, distribution
from wirevm.stream import batches
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/'e13_dialogue'))
from fit import examples,train
from alignment import Aligned,targets


def pairs(codec,domain):
    items=list(corpus.load(domain))
    assert len(items)%2==0
    by_id={uid:(uid,c,rows) for uid,c,rows in examples(codec,domain,True,items)}
    groups=[]
    for (a,sa,left),(b,sb,right) in zip(items[::2],items[1::2],strict=True):
        assert a!=b and sa==sb and left[-1]['text']!=right[-1]['text']
        assert left[-1]['role']==right[-1]['role']=='assistant'
        if sa!='train':continue
        group=[by_id[a],by_id[b]]
        if any(x[1]['unknown_actions'] for x in group):
            raise ValueError('Unrepresentable pair '+a)
        assert all(len(x[2])==1 for x in group)
        groups.append(group)
    random.Random(43).shuffle(groups)
    return groups


def run(models,codec,paired,replay,size,epochs,context,polarity=None):
    tag=('context-' if context else 'pairs-')+str(size)
    if polarity is not None:
        assert context and size==25
        tag='polarity-'+str(polarity)
    folder=root/tag
    folder.mkdir(exist_ok=True)
    work=models/'e14'/tag
    src=work/'vsa-scale-10'
    src.mkdir(exist_ok=True,parents=True)
    for f in ['assistant.zip','decodeNL.zip']:
        shutil.copy(models/'e13/aligned-4000/matched-10'/f,src/f)
    stats=Counter()
    source={}
    def record(name,items):
        counts=Counter()
        for _,c,_ in items:counts.update(c)
        stats.update(counts)
        source[name]=dict(counts,digest=sha256(''.join(t[0] for t in items).encode()).hexdigest())
    pairs=[]
    for name,rows in paired.items():
        percent=polarity if name=='paired-polarity' else size
        subset=rows[:len(rows)*percent//100]
        pairs.extend(subset)
        record(name,[x for g in subset for x in g])
    extension={}
    if context:
        from context import extend
        pairs,extension=extend(codec,pairs)
    rng=random.Random(37)
    rng.shuffle(pairs)
    pairs.sort(key=lambda g:max(len(x[2][0][0]) for x in g))
    groups=[assistant.pack_batch([x[2][0] for pair in pairs[i:i+10] for x in pair],device='cpu') for i in range(0,len(pairs),10)]
    for name,items in replay.items():
        record(name,items)
        groups.extend(batches([sample for _,_,samples in items for sample in samples],rng,20))
    assert sum(len(g[1]) for g in groups)==stats['target_wires']+stats['target_circuits']+stats['turn_ends']
    groups=[(*g,*targets(g,codec)) for g in groups]
    meta=dict(stats,sources=source,**extension,pairs=len(pairs),base='e13/aligned-4000',alignment_weight=.05,alignment_scale=12,
              aligned_turns=sum(len(g[5]) for g in groups))
    print(tag,stats,flush=True)
    log,bundle,out=train(10,work,codec,groups,meta,epochs,predictor=Aligned,lr=.0001)
    log['distribution']=distribution.build(out,bundle)
    (folder/'train.json').write_text(json.dumps(log,indent=2)+'\n')
    subprocess.run([sys.executable,'browser/export.py',bundle,work/'browser.zip'],stdout=(folder/'browser.json').open('w'),check=True)
    print('exported',tag,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('--sizes',type=int,nargs='+',default=[25,100])
    ap.add_argument('--epochs',type=int,default=3)
    ap.add_argument('--context',action='store_true')
    ap.add_argument('--polarity',action='store_true')
    opts=ap.parse_args()
    codec,_,_=assistant.load(opts.models/'control/vsa-scale-10')
    paired={name:pairs(codec,name) for name in ('paired-recall','paired-social')}
    replay={name:examples(codec,name,True)[:n] for name,n in [('practice-values',2500),('social-practice',2500)]}
    if opts.polarity:
        paired['paired-polarity']=pairs(codec,'paired-polarity')
        for size in opts.sizes:run(opts.models,codec,paired,replay,25,opts.epochs,True,size)
    else:
        for size in opts.sizes:run(opts.models,codec,paired,replay,size,opts.epochs,opts.context)
