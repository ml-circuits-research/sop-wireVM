"""Reproduce the E16 adaptation ID order and masked donor context without recomputing wire points."""
from bpe_data import root,prev,cache,encode,save,write,Tokenizer
import json,sys,random
from collections import defaultdict
from hashlib import sha256
from wirevm import corpus
sys.path.insert(0,str(prev))
from mine import panels,norm,base
social=['paired-social','paired-recall','paired-polarity','social-practice','practice-values','practice-continuity']

def length(ts):
    return sum(2+sum(c.count('\n')+2 for c in t['circuits']) for t in ts)

def arrange(rows,paired,meta):
    deny=panels()
    assert not meta.get('excluded_encoding')
    width=2 if paired else 1
    groups=[]
    for i in range(0,len(rows),width):
        block=rows[i:i+width]
        if block[0][1]!='train':continue
        if any(not all(t['circuits']) or (t['role']=='user' and norm(t['text']) in deny) for _,_,ts in block for t in ts):continue
        groups.append([(uid,ts,[]) for uid,_,ts in block])
    random.Random(501).shuffle(groups)
    if paired:
        donors=[g[0] for g in groups if length(g[0][1])-1<60]
        rng=random.Random(413)
        count=extra=0
        for i,g in enumerate(groups):
            cap=88-max(length(ts) for _,ts,_ in g)
            if rng.random()<.75:
                for _ in range(15):
                    uid,donor,_=rng.choice(donors)
                    if uid not in {u for u,_,_ in g} and length(donor)<=cap:
                        groups[i]=[(u,ts,donor) for u,ts,_ in g]
                        count+=1
                        extra+=2*length(donor)
                        break
        assert count==meta['prefixed_pairs'] and extra==meta['extra_context_positions']
    groups.sort(key=lambda g:max(length(ts)+length(extra) for _,ts,extra in g))
    return [s for g in groups for s in g]

def build():
    report={}
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    natural=defaultdict(list)
    selected=base/'selected.jsonl'
    assert sha256(selected.read_bytes()).hexdigest()==json.loads((prev/'selection.json').read_text())['sha256']
    with selected.open() as f:
        for line in f:
            name,uid,j,u,t=json.loads(line)
            natural[name].append((uid+'-'+str(j),'train',[u,t]))
    for name,meta in json.loads((prev/'batches.json').read_text())['sources'].items():
        rows=list(corpus.load(name)) if name in social else natural[name]
        grouped=arrange(rows,name.startswith('paired-'),meta)
        result=save('adapt-'+name,grouped,tok,dict(practice=name in social))
        assert result['items']==meta['items'] and result['ids']==meta['digest'],name
        report['adapt-'+name]=result
        print(name,result['items'],flush=True)
    write(root/'bpe-practice.json',report)
if __name__=='__main__':build()
