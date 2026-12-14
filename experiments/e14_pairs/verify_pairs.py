"""Audit pair integrity and exact prompt overlap independently of generation."""
from collections import Counter
from pathlib import Path
import csv
import json
from wirevm import corpus

root=Path(__file__).parent
def norm(s):
    return ' '.join(s.casefold().split()).strip(' .?!')


def validate(name,avoid):
    rows=list(corpus.load(name))
    stats=Counter()
    seen=set()
    prompt=set()
    answers=set()
    for (a,sa,left),(b,sb,right) in zip(rows[::2],rows[1::2],strict=True):
        assert a!=b and sa==sb and not seen.intersection([a,b])
        seen.update([a,b])
        assert left[-1]['text']!=right[-1]['text']
        stats[sa+'_pairs']+=1
        if sa!='train':continue
        if name in ('paired-social','paired-polarity'):assert left[:-2]==right[:-2] and left[-2]!=right[-2]
        if name=='paired-polarity':
            assert all('news' not in arm[0]['text'].casefold() for arm in (left,right))
        if left[:-2]==right[:-2]:stats['same_prior_turns']+=1
        if left[-2]==right[-2]:stats['same_final_question']+=1
        for arm in left,right:
            assert all(t['role']==('user','assistant')[i%2] and all(t['circuits']) for i,t in enumerate(arm))
            prompt.update(norm(t['text']) for t in arm[::2])
            answers.update(norm(t['text']) for t in arm[1::2])
            stats['assistant_turns']+=len(arm)//2
    overlap=sorted(avoid.intersection(prompt))
    return dict(stats,distinct_answers=len(answers),distinct_prompts=len(prompt),panel_overlap=overlap)


if __name__=='__main__':
    avoid=set()
    for p in (root/'cases.csv',root.parent/'e13_dialogue/cases.csv',root.parent/'e13_dialogue/contrast.csv'):
        with p.open() as f:
            avoid.update(norm(v) for row in csv.DictReader(f) for k,v in row.items() if k in ('user','lead','left','right'))
    print(json.dumps({name:validate(name,avoid) for name in ('paired-recall','paired-social','paired-polarity')},indent=2))
