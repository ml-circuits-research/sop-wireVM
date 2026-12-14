"""Fixed held-out response tests across the continuation. No gradients, sampling or gold-history leaks."""
from paired import store
from hashlib import sha256
import argparse,json,random,sys,time
from pathlib import Path
import numpy as np
from volume import measure
from extend import write
from wirevm import assistant, corpus
from wirevm.stream import convert
from wirevm.sop import parse

root=Path(__file__).parent
sys.path.insert(0,str(root.parent/'e11_scale'))
from curve import panel,predict,summarize

def same_dialogue(codec,n=512):
    """Assign two real responses to distinct prompts in the same dialogue. Show no other turns."""
    pool=[]
    seen=set()
    for uid,split,raw in corpus.load('soda-spacy-v1'):
        if split!='test' or uid in seen or len(raw)<4 or not all(all(t['circuits']) for t in raw):continue
        seen.add(uid)
        ts=convert(raw)
        eligible=[]
        for i,(u,a) in enumerate(zip(ts,ts[1:])):
            if u['role']!='user' or a['role']!='assistant':continue
            if not (4<=len(u['text'].split())<=24 and 4<=len(a['text'].split())<=24):continue
            if any(v not in codec.vocab for s in a['circuits'] for w in parse(s) for _,v in w.strings()):continue
            eligible.append(i)
        if len(eligible)<2:continue
        left,right=eligible[0],eligible[-1]
        if any(ts[left+j]['text'].casefold()==ts[right+j]['text'].casefold() for j in (0,1)):continue
        pool.append((uid,ts,left,right))
    rng=random.Random(337)
    items=[]
    # Require the same literal action sequence for a candidate under either prompt.
    chooser=codec.prefer_copy
    try:
        codec.prefer_copy=lambda value:False
        for uid,ts,left,right in rng.sample(pool,n):
            fields={}
            for i,prompt in enumerate((left,right)):
                for j,answer in enumerate((left,right)):
                    (x,y),=codec.chunks([ts[prompt],ts[answer+1]])
                    assert all(s<0 for _,_,src in y for s in src)
                    seq=[ids for _,ids,_ in y]
                    assert all(codec.ids[assistant.UNKNOWN] not in row for row in seq)
                    if not i:fields[j]=seq
                    else:assert seq==fields[j]
                    items.append((f'{uid}.{prompt}.{answer+1}',x,y))
    finally:
        codec.prefer_copy=chooser
    return items

def summarize_pairs(scores,ids):
    values=np.array([scores[k] for k in ids],dtype='d').reshape(-1,4,4)
    loss=values[:,:,0]
    delta=loss[:,1]+loss[:,2]-loss[:,0]-loss[:,3]
    return dict(pairs=len(delta),preferred=int((delta>0).sum()),ties=int((delta==0).sum()),
                nll=round(values[:,[0,3],0].sum()/values[:,[0,3],1].sum(),6))

def run(models,watch):
    def stages():
        for wave in (10,13,17,21,25,29,33,37,39):
            yield wave,''
            if wave in (10,39):
                for step in ('mixed','focused'):
                    yield wave,step
    panels=None
    base={}
    report={}
    while True:
        volumes=measure()
        for wave,stage in stages():
            tag=f'wave-{wave:02d}'+('/'+stage if stage else '')
            folder=root/tag
            if tag in report or wave not in volumes:continue
            if not (folder/('browser.json' if stage else 'package.json')).exists():continue
            src=models/'e16'/tag
            digest=sha256((src/'assistant.zip').read_bytes()).hexdigest()
            if stage:
                doc=json.loads((folder.parent/'adapt.json').read_text())
                desc=next(r for r in doc['phases'] if r['stage']==stage)['distribution']
            else:desc=json.loads((folder/'package.json').read_text())
            assert desc['sha256']['assistant.zip']==digest
            codec,net,idx=assistant.load(src)
            assert idx==wave
            if panels is None:
                symbols=codec.symbols
                panels={s:panel(s,codec,192) for s in ('soda-spacy-v1','everyday-spacy-v1')}
                pairs=same_dialogue(codec)
                keys=[k for k,_,_ in pairs]
                assert len(keys)==len(set(keys))
            assert symbols==codec.symbols
            row=dict(sha256=digest,pretraining_wires=volumes[wave]['wires'])
            for name,test in panels.items():
                scores=predict(net,codec,test)
                row[name]=summarize(scores,base.get((stage,name)))
                if wave==10:base[stage,name]=scores
            scores=predict(net,codec,sorted(pairs,key=lambda x:len(x[1])))
            row['within']=summarize_pairs(scores,keys)
            store(folder/'within.csv',([*k.split('.'),float(scores[k][0]),int(scores[k][1])] for k in keys))
            report[tag]=row
            write(root/'curve.json',report)
            print(tag,row['pretraining_wires'],row['soda-spacy-v1']['nll'],row['everyday-spacy-v1']['nll'],row['within'],flush=True)
        if not watch or len(report)==len(list(stages())):break
        time.sleep(45)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('--watch',action='store_true')
    opts=ap.parse_args()
    run(opts.models,opts.watch)
