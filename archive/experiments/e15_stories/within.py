"""Harder continuation test. Assign two sentences to their local contexts in the same held-out story."""
from pathlib import Path
import random
import json
import sys
import csv
from tokenizers import Tokenizer
from compare import root,data,WireLM,a,archive,validate,pairs

folder=Path(sys.argv[1])/'e15'
tok=Tokenizer.from_file(str(folder/'tokenizer.json'))
held=[]
seen=set()
for name in ('scale-stories-0000','scale-stories-0001'):
    for uid,split,t in data(name):
        if split!='test' or len(t['circuits'])<9 or uid in seen:continue
        seen.add(uid)
        if t['texts'][3]==t['texts'][8]:continue
        slices=[(uid+suffix,{k:t[k][i:i+4] for k in ('texts','circuits')}) for suffix,i in [('A',0),('B',5)]]
        if all(sum(c.count('\n')+1 for c in row['circuits'])<72 for _,row in slices):held.append(slices)
random.Random(407).shuffle(held)
held=held[:512]
report={}
tests=None
for tag in ['pass-4','more-2']:
    codec,wire,_=a.load(folder/tag)
    cfg,weights=archive.unpack(folder/tag/'token.zip')
    text=WireLM(cfg['vocab'],6,384,6,512).to(a.DEVICE)
    text.load_state_dict(weights)
    if tests is None:
        tests=[row for story in held for row in pairs(story,codec,tok)]
        assert len(tests)==4*len(held)
    result,rows=validate(wire,text,codec,tests)
    with (root/('within-'+tag+'.csv')).open('w') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(['pair','wire_nll_sum','actions','bpe_nll_sum','tokens'])
        wr.writerows(rows)
    print(tag,result,flush=True)
    report[tag]=result
(root/'within.json').write_text(json.dumps(report,indent=2)+'\n')
