"""Audit the completed run using only its own local frames and decisions."""
from collections import Counter
import csv, gzip, json, pickle, re
from pathlib import Path
import numpy as np

out=Path('rezultate')
with (out/'frames.pkl').open('rb') as f:
    data=pickle.load(f)
norm=lambda s:re.sub(r'[^a-z0-9 ]','',s.lower()).strip()
def rows(split):
    for ident, turns in data[split]:
        yield ident,tuple(norm(t) for _,t,_ in turns)
train=dict(rows('train'))
test=dict(rows('test'))
assert len(train)==len(data['train']) and len(test)==len(data['test'])
by_split={}
for path in sorted(Path('../../sop-llm-dataset/dataset/scale-soda-0120').glob('part*.csv.gz')):
    with gzip.open(path,'rt') as f:
        for r in csv.DictReader(f):
            assert by_split.setdefault(r['item'],r['split'])==r['split']
cs={words for words in train.values()}
training={w for words in train.values() for w in words}
bigrams={(u,v) for words in train.values() for u,v in zip(words,words[1:])}
contexts={(words[max(0,i-4):i],words[i]) for words in train.values() for i in range(1,len(words))}
turns=[];points=[]; conversations=[]
for j,(key,dialog) in enumerate(data['test']):
    ids=[]
    for i,(speaker,text,_) in enumerate(dialog):
        if i: points.append((j,i))
        ids.append(len(turns))
        turns.append((j,i,speaker,norm(text)))
    conversations.append(ids)
rng=np.random.default_rng(20261215)
pick=rng.choice(len(points),size=5000,replace=False)
c=Counter()
sizes=Counter()
used=set()
new=[]
for e in pick:
    j,i=points[e]
    used.add(j)
    ids=conversations[j]
    _,_,role,true=turns[ids[i]]
    ctx=ids[max(0,i-4):i]
    text=tuple(turns[k][3] for k in ctx)
    c['non_alternation']+=turns[ids[i-1]][2]==role
    c['seen_text']+=true in training
    c['seen_previous_and_text']+=(text[-1],true) in bigrams
    c['seen_context_and_text']+=(text,true) in contexts
    new.append(true not in training)
    neg=[]
    while len(neg)<99:
        k=int(rng.integers(len(turns)))
        if turns[k][3]!=true and turns[k][3]:neg.append(k)
    c['same_dialogue_draws']+=sum(turns[k][0]==j for k in neg)
    c['panel_with_same_dialogue']+=any(turns[k][0]==j for k in neg)
    c['opening_draws']+=sum(turns[k][1]==0 for k in neg)
    c['panel_with_duplicate_text']+=len({turns[k][3] for k in neg})<99
    c['panel_with_duplicate_index']+=len(set(neg))<99
    eligible=[k for k in ids if k!=ids[i] and turns[k][3]!=true and k not in ctx]
    if eligible:
        sizes[len(eligible)+1]+=1
        c['no_same_speaker_distractor']+=not any(turns[k][2]==role for k in eligible)
        c['only_future_distractors']+=all(turns[k][1]>i for k in eligible)
        c['same_speaker_distractors']+=sum(turns[k][2]==role for k in eligible)
        c['distractors']+=len(eligible)
summary=dict(train=len(train),test=len(test),split=dict(Counter(by_split[k] for k in test)),
             shared_id=len(train.keys()&test.keys()),shared_dialogues=sum(t in cs for t in test.values()),
             distinct_test_dialogues_in_panel=len(used),eligible_sizes=dict(sorted(sizes.items())),panel=c)
for name in ('wnco','wnco-code64','wnco-code16','wnco-regress'):
    mask=np.array(new)
    hits=np.load(out/('hits-'+name+'.npy'))
    assert round(100*hits.mean(),2)==json.loads((out/('result-'+name+'.json')).read_text())['predicted']['first %']
    summary[name]=dict(new_n=int(mask.sum()),new_hits=int(hits[mask].sum()),seen_hits=int(hits[~mask].sum()))
print(summary)
Path('audit.json').write_text(json.dumps(summary,indent=2)+'\n')
