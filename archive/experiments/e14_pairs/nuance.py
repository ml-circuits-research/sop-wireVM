"""Report exact response collisions and inspect what the public predictor actually receives."""
from pathlib import Path
from collections import Counter
import csv
import numpy as np
import json
from wirevm.converse import Chat
root=Path(__file__).parent
bot=Chat(Path('models/chat-social-17316.zip'))
with (root/'tone.csv').open() as f:
    tones={r['response']:r['tone'] for r in csv.DictReader(f)}

def check(path):
    data=json.loads(path.read_text())
    assert len(data)==48 and len({r["user"] for r in data})==48
    matched=[]
    counts=Counter()
    vectors=[]
    for row in data:
        words=row['sop'].casefold()
        assert all(f'"{w}"' in words for w in (row['adjective'],'news'))
        assert ('"some"' in words)==row['some']
        assert row['text'] and row['output']
        points=np.stack([p for p,_,_ in bot.codec.rows([dict(role='user',circuits=[row['sop']])])])
        vectors.append(points)
        counts['celebrate_'+row['adjective']]+=int('celebrate' in row['text'])
        tone=tones[row['text']]
        matched.append(tone==row['adjective'])
        counts[row['adjective']+'_matched']+=int(matched[-1])
        counts['drift']+=row['drift']
        counts['practice']+=int('keep practicing' in row['text'])
    for i in range(0,len(data),4):
        for a,b,label in [(0,1,'polarity'),(2,3,'polarity'),(0,2,'determiner'),(1,3,'determiner')]:
            l,r=data[i+a],data[i+b]
            assert l['start']==r['start']
            assert (l['some']==r['some'])==(label=='polarity')
            assert (l['adjective']==r['adjective'])==(label=='determiner')
            counts[label+'_pairs']+=1
            counts[label+'_both_matched']+=int(matched[i+a] and matched[i+b])
            counts[label+'_same_input_points']+=int(np.array_equal(vectors[i+a],vectors[i+b]))
            for key in ('output','text'):
                counts[label+'_same_'+key]+=int(l[key]==r[key])
    return counts
models={r:root/f'nuance-{r}.json' for r in ['rvss','brainvss']}
models.update({p.parent.name:p for p in sorted(root.glob('*/nuance.json'))})
print(json.dumps({name:check(p) for name,p in models.items()},indent=2))
