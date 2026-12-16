"""Audit full SODA exposure, including the smaller prefix actually shipped with E18."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json,sys
from pathlib import Path
from wirevm import corpus
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'e16_transfer'))
from mine import norm

def counts(name):
    tally=Counter()
    for _,split,ts in corpus.load(name):
        if split!='train' or not all(all(t['circuits']) for t in ts):continue
        first=ts[0]['role']
        for i,t in enumerate(ts):
            if t['role']==first:continue
            assert i>0
            tally[(norm(t['text']),norm(ts[i-1]['text'])=='why')]+=1
    return tally
def stats(replies,why,brief):
    return dict(turns=replies.total(),distinct=len(replies),brief_matches=sum(replies[v] for v in brief),
                ten_most_frequent=sum(v for k,v in replies.most_common(10)),why=why.total(),
                why_distinct=len(why),why_because=sum(v for k,v in why.items() if 'because' in k.split()))
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        from audit import replies
        brief=set(replies())
        result={}
        all_turns=Counter()
        why=Counter()
        plan=json.loads((root.parent/'e16_transfer/train.json').read_text())['episodes']
        for left,right in [(0,22),(22,39)]:
            names=[name for step in plan[left:right] for name in step['sources'] if 'soda' in name]
            for part in pool.map(counts,names):
                for (reply,short),n in part.items():
                    all_turns[reply]+=n
                    if short:why[reply]+=n
            result[str(right)]=stats(all_turns,why,brief)
            print(right,result[str(right)],flush=True)
        (root/'diversity.json').write_text(json.dumps(result,indent=2)+'\n')
