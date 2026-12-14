"""Train on complete reactions, varying the rate of an optional final interrogative."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,sys
from questions import root,base,write,practice,questions,count
from prepare import prepare,social
import torch

folder=base.parent/'e18'
def shorten(rows):
    for uid,split,turns in rows:
        last=False
        for i,t in enumerate(turns):
            if t['role']!='assistant':continue
            if len(t['texts'])>1 and '?' in t['texts'][-1] and not any('?' in x for x in t['texts'][:-1]):
                # Keep half of optional questions, one in ten after a question. No runtime rule.
                draw=int(sha256(f'brief-1/{uid}/{i}'.encode()).hexdigest()[:12],16)%10
                if draw>=(1 if last else 5):
                    t['texts']=t['texts'][:-1]
                    t['circuits']=t['circuits'][:-1]
                    t['text']=' '.join(t['texts'])
            last=bool(questions(t))
    return rows
def build(name):
    rows=[(uid,'train',ts) for uid,ts in practice(name)]
    before=count(ts for _,_,ts in rows)
    after=count(ts for _,_,ts in shorten(rows))
    ids=sorted(uid for uid,_,_ in rows)
    assert len(ids)==len(set(ids))
    del rows
    def transform(rows):
        assert ids==sorted(uid for uid,_,_ in rows)
        return shorten(rows)
    _,meta=prepare(name,transform=transform,output=folder/'batches')
    assert before['turns']==after['turns']==meta['turn_ends']
    assert not meta.get('excluded_encoding')
    print(name,before['with_question'],after['with_question'],flush=True)
    return name,meta,before,after

if __name__=='__main__':
    assert not torch.cuda.is_available()
    old=json.loads((root.parent/'e16_transfer/batches.json').read_text())
    with ProcessPoolExecutor(3) as pool:results=list(pool.map(build,social))
    report={'sources':{},'frequencies':{}}
    for name,meta,first,second in results:
        for k in ('items','turn_ends','batches'):assert old['sources'][name][k]==meta[k]
        report['sources'][name]=meta
        report['frequencies'][name]={'before':first,'after':second}
    for k in ('before','after'):
        print(k,sum(row[k]['with_question'] for row in report['frequencies'].values()))
    write(root/'brief.json',report)
