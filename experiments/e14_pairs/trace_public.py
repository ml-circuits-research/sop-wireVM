"""Reproduce one archived public response and record learned boundary decisions in the predictor."""
import json
from collections import Counter
from pathlib import Path
import zipfile
import sys
import torch
from wirevm import corpus,assistant as a
from wirevm.converse import Chat

root=Path(__file__).parent
archive=root.parent/'e12_social'
public=Path(sys.argv[1]) if len(sys.argv)>1 else Path('../nlu-demo/docs/build/wire/social.zip')
rows=json.loads((archive/'rvss.json').read_text())
target=rows[7]['reply']
counts=Counter()
frequency=Counter()
related=Counter()
contexts=set()
for uid,split,ts in corpus.load('social-practice'):
    if split!='train':continue
    for j,t in enumerate(ts):
        if t['role']!='assistant':continue
        counts['training_turns']+=1
        frequency[t['text']]+=1
        if 'news' in ts[j-1]['text'].casefold():
            related[t['text']]+=1
        if t['text']==target:
            counts['matches']+=1
            counts['exchange_'+str((j+1)//2)]+=1
            contexts.add(ts[j-1]['text'])
counts['prompts']=len(contexts)
counts['distinct_targets']=len(frequency)
counts['rank']=1+sum(n>frequency[target] for n in frequency.values())
from hashlib import sha256
digest=sha256(public.read_bytes()).hexdigest()
assert digest==json.loads((archive/'browser.json').read_text())['sha256']
with zipfile.ZipFile(public) as z:
    contained=any(target.encode() in z.read(f) for f in z.namelist())
bot=Chat(Path('models/chat-social-17316.zip'))
trace=[]
def read_logits(module,args,out):
    # Called once per action. Save scores so we can check the first action of each step.
    if len(scores)==0:
        scores.append((out.reshape(-1) @ bot.codec.book.T / a.ATOM_DIM**.5).cpu())
previous=bot.predict
scores=[]
def step(prefix,complete):
    scores.clear()
    action=previous(prefix,complete)
    n=len(prefix.types)
    types=prefix.pending.get(n,bot.codec.enc.contract.slots)
    if n and not prefix.pending:boundary=a.SENT
    elif not n and complete:boundary=a.TURN
    else:boundary=None
    row=dict(position=n,pending=len(prefix.pending),action=action[0] if len(action)==1 else action[1][0])
    if boundary:
        logits=scores[0]
        best=max(float(logits[bot.codec.ids[('type',t)]]) for t in types)
        margin=float(logits[bot.codec.ids[boundary]])-best
        assert (margin>0)==(len(action)==1)
        row.update(boundary=boundary[0],margin_over_best_type=round(margin,4))
    trace.append(row)
    return action
assert rows[6]['session']==rows[7]['session'] and rows[6]['turn']=='1'
bot.respond(dict(role='user',circuits=rows[6]['input']))
handle=bot.net.query.register_forward_hook(read_logits)
bot.predict=step
out=bot.respond(dict(role='user',circuits=rows[7]['input']))
handle.remove()
assert out['text']==target and out['status']=='complete'
print(json.dumps(dict(browser=digest,exact_utf8_in_zip_payload=contained,frequency=counts,most_frequent=frequency.most_common(1),news=related,
                      input=rows[7]['user'],reply=target,sizes=[len(t.splitlines()) for t in out['circuits']],
                      status=out['status'],decisions=trace),indent=2))
