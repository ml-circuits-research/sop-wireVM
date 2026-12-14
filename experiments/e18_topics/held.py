"""One masked confirmation after fixing the browser candidate. Never use as a training source."""
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import csv,json,sys
import numpy as np
folder=Path(__file__).resolve().parent/'held'
review=folder.parent.parent/'e17_review'
sys.path.insert(0,str(review))
import ab
from blind import write,randomizer
arms=['old-direct','old-search','brief-direct','brief-search','bpe']
cases=review/'holdout.csv'
assert sha256(cases.read_bytes()).hexdigest()==(review/'holdout.sha256').read_text().split()[0]
with cases.open() as f:script=list(csv.DictReader(f))
assert len(script)==80 and len(set(x['session'] for x in script))==20
folder.mkdir(exist_ok=True)
ab.private=ab.private/'confirm'
ab.private.mkdir(exist_ok=True)

def bpe():
    import bpe_chat as m
    cfg,weights=m.archive.unpack(m.out/'wave-39-focused.zip')
    tok=m.Tokenizer.from_str(cfg['tokenizer'])
    net=m.WireLM(**m.params)
    net.load_state_dict(weights)
    net.to(m.device).eval()
    replies=[]
    for t in script:
        if t['turn']=='1':history=[]
        replies.append(m.generate(net,tok,history,t['user']))
    write(folder/'bpe.json',replies)

def data():
    result=defaultdict(dict)
    for arm in arms:
        for item,row in zip(script,json.loads((folder/(arm+'.json')).read_text()),strict=True):
            if item['turn']=='1':history=[]
            history.append([item['user'],row['text']])
            result[item['session'],item['turn']][arm]=history.copy()
    return result

def prepare():
    rng=randomizer('confirm-18')
    all_rows=data()
    ids=list(dict.fromkeys(s for s,t in all_rows))
    rng.shuffle(ids)
    packet=[]
    for s in ids:
        order=rng.sample(arms,len(arms))
        turns=[]
        for i in range(1,5):
            row=all_rows[s,str(i)]
            unique={ab.key(row[a]):row[a] for a in order}
            turns.append(list(unique.values()))
        packet.append(turns)
    path=ab.private/'blind-0.json'
    if path.exists():assert json.loads(path.read_text())==packet
    else:write(path,packet)

def report():
    with (folder/'blind.csv').open() as f:grades={r['key']:r['label'] for r in csv.DictReader(f)}
    result={}
    table=data()
    scores={}
    for a in arms:
        labels=[grades[ab.key(r[a])] for r in table.values()]
        scores[a]=np.array([x!='odd' for x in labels],dtype=int).reshape(-1,4)
        assert all(r[a][-1][1] or grades[ab.key(r[a])]=='odd' for r in table.values())
        result[a]=dict(Counter(labels),plausible=int(scores[a].sum()),clean=int(scores[a].all(1).sum()))
    rng=np.random.default_rng(618)
    draws=rng.integers(20,size=(10000,20))
    changes={}
    for src in ['old-direct','old-search','brief-search','bpe']:
        diff=scores['brief-direct']-scores[src]
        ci=np.quantile(100*diff.mean(1)[draws].mean(1),[.025,.975])
        changes[src]=dict(gained=int((diff==1).sum()),lost=int((diff==-1).sum()),
                           gain_pp=round(100*float(diff.mean()),2),bootstrap_95_pp=ci.round(2).tolist())
    write(folder/'comparison.json',dict(results=result,brief_direct_minus=changes))
    print(result,changes)

if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='inputs':write(folder/'cases.json',script)
    elif cmd=='bpe':bpe()
    elif cmd=='prepare':prepare()
    elif cmd=='report':report()
    else:
        # Reuse the common masked display and scoring format.
        ab.review(0,cmd,int(sys.argv[2]),int(sys.argv[3]),
                  sys.argv[4].split() if cmd=='rate' else [],ratings=folder/'blind.csv')
