"""Freeze a natural-language transfer panel using held-out everyday prompts without their answers."""
from pathlib import Path
import csv
import random
from wirevm import corpus

name='everyday-spacy-v1'
seen=set()
test={}
for _,split,turns in corpus.load(name):
    for t in turns:
        if t['role']=='user':
            if split=='train':
                seen.add(t['text'])
    if split=='test' and len(turns)>=4:
        # Skip the greeting. Keep the first substantive user request and its follow-up.
        groups=[t['text'] for t in turns if t['role']=='user' and len(t['text'].split())>4]
        if len(groups)>=2:
            test[groups[0]]=groups[:2]
eligible=[pair for pair in test.values() if not set(pair).intersection(seen)]
rng=random.Random(284)
with Path(__file__).with_name('transfer.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['session','turn','user','criterion'])
    for i,pair in enumerate(rng.sample(eligible,20)):
        for j,user in enumerate(pair):
            w.writerow([i,j+1,user,'Relevant and useful, or request missing information'])
