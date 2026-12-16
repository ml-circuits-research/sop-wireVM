"""Pairwise score comparisons and an unfiltered greedy repetition diagnostic."""
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

root=Path(__file__).parent
def compare(tag):
    with (root/(tag+'.csv')).open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)%4==0
    counts=Counter()
    for i in range(0,len(rows),4):
        group=rows[i:i+4]
        a,b=group[1]['pair'].split('-')
        assert a!=b and [r['pair'] for r in group]==[x+'-'+y for x in (a,b) for y in (a,b)]
        correct=[]
        for model in ['wire','bpe']:
            aa,ab,ba,bb=[float(row[model+'_nll_sum']) for row in group]
            assert aa+bb!=ab+ba
            correct.append(aa+bb<ab+ba)
        counts[['neither','wire_only','bpe_only','both'][correct[0]+2*correct[1]]]+=1
    n=counts['wire_only']+counts['bpe_only']
    k=min(counts['wire_only'],counts['bpe_only'])
    p=min(1.,2*sum(math.comb(n,i) for i in range(k+1))/2**n)
    return dict(counts,p_two_sided=round(p,7))

def repeats(text):
    words=re.findall(r"\w+",text.casefold())
    trigrams=Counter(zip(words,words[1:],words[2:]))
    sentences=[' '.join(re.findall(r"\w+",s.casefold())) for s in re.split(r'[.!?]+',text)]
    sentences=[s for s in sentences if s]
    return len(sentences)!=len(set(sentences)) or max(trigrams.values(),default=0)>=3

scores={tag:compare(tag) for tag in ['pass-1','pass-4','more-2','within-pass-4','within-more-2']}
samples={}
for tag in ['pass-1','pass-4','more-2']:
    rows=json.loads((root/(tag+'-samples.json')).read_text())
    assert len(rows)==12
    texts={'wire':[r['wire']['text'] for r in rows],'bpe':[r['bpe'] for r in rows]}
    samples[tag]={k:dict(empty=sum(not s.strip() for s in v),repeat=sum(map(repeats,v))) for k,v in texts.items()}
print(json.dumps(dict(paired=scores,greedy_12=samples),indent=2))
