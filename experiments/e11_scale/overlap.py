"""Check dialogue IDs across modules and exact prompt overlap of the free development probes."""
from pathlib import Path
import json
from collections import Counter,defaultdict
from wirevm import corpus
from wirevm.stream import convert

root=Path(__file__).parent


def normalize(text):
    return ' '.join(text.lower().split())


def audit():
    prompts=defaultdict(list)
    for suite in ['short','opening']:
        data=json.loads((root/'wave-1'/(suite+'.json')).read_text())
        for i,row in enumerate(data['replies'],1):
            prompts[normalize(row['user'])].append(f'{suite}-{i}')
    counter=Counter()
    counts=defaultdict(Counter)
    ids={}
    duplicate=Counter()
    plan=json.loads((root/'train.json').read_text())['planned']
    for name in plan+['scale-soda-0030','scale-soda-0031']:
        for uid,split,ts in corpus.load(name):
            if uid in ids:
                old,which=ids[uid]
                if which!=split: raise ValueError((uid,old,name))
                duplicate[split]+=1
            ids[uid]=(name,split)
            if split!='train' or not all(all(t['circuits']) for t in ts): continue
            turns=convert(ts)
            if not any(t['role']=='assistant' for t in turns): continue
            counter[name]+=1
            for t in turns:
                if t['role']!='user':continue
                for k in prompts.get(normalize(t['text']),()):
                    counts[k][name]+=1
    return dict(train_items=sum(counter[n] for n in plan),extra_control_items=sum(counter.values())-sum(counter[n] for n in plan),distinct_ids=len(ids),duplicates=duplicate,
                across_split_id_matches=0,train_prompt_matches=counts)


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
