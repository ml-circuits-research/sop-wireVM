"""Test whether the response gets higher probability under the matching history.
For short follow-ups keep the last user message identical. Swap only the earlier exchange.
"""
import random,sys,json
from hashlib import sha256
from prepare_mix import a,root,base,corpus,encode,positions,norm
from wirevm import archive
sys.path.insert(0,str(root.parent/'e16_transfer'))
from track import summarize_pairs,predict
from wirevm.sop import parse

def examples(codec,kind,n=256):
    names=['instruct-advice','instruct-questions'] if kind=='instructions' else [f'scale-soda-{i:04d}' for i in range(20)]
    seen=set()
    for name in names:
        for uid,split,ts in corpus.load(name):
            if split!='test' or uid in seen or not all(all(t['circuits']) for t in ts):continue
            for i in range(1 if kind=='instructions' else 3,len(ts)):
                if kind=='instructions':
                    if i!=1 or ts[i]['role']!='assistant' or ts[0]['role']!='user':continue
                elif len(ts[i-1]['text'].split())>4:continue
                seq=ts[max(0,i-3):i+1]
                if any(x['role']==y['role'] for x,y in zip(seq,seq[1:])):continue
                if sum(map(positions,seq[:-1]))>75 or positions(seq[-1])>62 or len(seq[-1]['circuits'])>4:continue
                if any(v not in codec.vocab for s in seq[-1]['circuits'] for w in parse(s) for _,v in w.strings()):continue
                yield uid,[dict(t,role=('user','assistant')[j%2]) for j,t in enumerate(seq)]
                seen.add(uid)
                if len(seen)>=n*3:return
                break

def test_set(codec,kind,n=256):
    data=list(examples(codec,kind,n))
    rng=random.Random(742)
    rng.shuffle(data)
    items=[]
    pairs=[]
    for (u,left),(v,right) in zip(data[::2],data[1::2]):
        if norm(left[-1]['text'])==norm(right[-1]['text']):continue
        rows=[]
        for i,history in enumerate([left,right]):
            for j,answer in enumerate([left,right]):
                ts=history[:-1]+answer[-1:] if kind=='instructions' else history[:2]+answer[-2:]
                rows.append(encode(codec,ts))
        if not all(rows):continue
        for j in range(2):
            assert [r[1:] for r in rows[j][1]]==[r[1:] for r in rows[j+2][1]]
        pairs.append((u,v))
        items.extend(((u,v,k),*row) for k,row in enumerate(rows))
        if len(pairs)==n:break
    assert len(pairs)==n,(kind,len(pairs))
    return items,sha256(json.dumps(pairs).encode()).hexdigest()

def run(tags):
    panels={}
    report={}
    for tag in tags:
        path=base.parent/'models'/('e18/wave-22/brief' if tag=='brief' else 'e20/'+tag)
        cfg,state=archive.unpack(path/'assistant.zip')
        if not panels:
            codec=a.Codec(cfg['schema'],cfg['vocab'],None)
            codec.prefer_copy=lambda value:False
            for kind in ['followup','instructions']:panels[kind]=test_set(codec,kind,180 if kind=='instructions' else 256)
        assert codec.vocab==cfg['vocab']
        net=a.Assistant(cfg['width'],cfg['layers'],pure=True).to(a.DEVICE).eval()
        net.load_state_dict(state)
        report[tag]={}
        for name,(items,digest) in panels.items():
            scores=predict(net,codec,items)
            result=summarize_pairs(scores,[k for k,x,y in items])
            report[tag][name]=dict(**result,sha256=digest)
            print(tag,name,result,flush=True)
        (root/'context.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':run(sys.argv[1:])
