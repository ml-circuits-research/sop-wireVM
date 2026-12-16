"""Count full normalized answers in actual E18 social training and free decodes."""
from pathlib import Path
from collections import Counter
import json,sys
root=Path(__file__).resolve().parent
prev=root.parent/'e18_topics'
sys.path.insert(0,str(prev))
from questions import practice,inputs,base,norm,social,write
from brief import shorten

def replies():
    for name in social:
        if name in ('practice-values','paired-recall'):continue
        for _,_,ts in shorten([(uid,'train',ts) for uid,ts in practice(name)]):
            yield from (norm(t['text']) for t in ts if t['role']=='assistant')

def stats(c):
    return dict(turns=c.total(),distinct=len(c),top10=sum(v for k,v in c.most_common(10)),frequent=c.most_common(10))

def run():
    c=Counter(replies())
    with (base/'selected.jsonl').open() as f:soda=Counter(norm(json.loads(row)[-1]['text']) for row in f)
    result=dict(brief=stats(c),soda=stats(soda))
    for variant,path,tag in [('mixed',root/'mixed','greedy'),('direct',prev/'wave-22','brief-greedy'),('search',prev/'wave-22','brief-selector')]:
        out=Counter()
        for key in ['short','long','fresh']:
            data=json.loads((path/f'{key}-{tag}.json').read_text())
            out.update(norm(r['text']) for u,r in zip(inputs(key),data,strict=True) if u['group']=='social')
        assert out.total()==131
        result[variant]=dict(**stats(out),in_brief=sum(out[k] for k in c),in_soda=sum(out[k] for k in soda))
    write(root/'audit.json',result)
    for k,v in result.items():print(k,v)
if __name__=='__main__':run()
