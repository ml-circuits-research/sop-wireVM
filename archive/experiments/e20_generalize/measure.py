"""Free-response diagnostics separate topical word reuse, common phrases and native validity."""
import json,sys
from collections import Counter
from audit import root,prev,inputs,norm,replies,write
from wirevm.sop import parse

def load(tag,panel):
    path=prev/f'wave-22/{panel}-brief-greedy.json' if tag=='brief' else root/tag/f'{panel}-greedy.json'
    return json.loads(path.read_text())

def words(circuits):
    return set(v.lower() for c in circuits for w in parse(c) for k,v in w.strings() if v.isalpha())

def run(tags):
    templates=set(replies())
    freq=Counter()
    for panel in ('short','long','fresh'):
        for row in inputs(panel):freq.update(words(row['input']))
    report={}
    for tag in tags:
        counts=Counter()
        text=Counter()
        for panel in ('short','long','fresh'):
            for u,r in zip(inputs(panel),load(tag,panel),strict=True):
                if u['turn']=='1':seen=set()
                key=norm(r['text'])
                if u['group']=='social':
                    text[key]+=1
                    specific={v for v in words(u['input']) if freq[v]<=3}
                    out=words(r.get('output',[]))
                    counts.update(turns=1,brief=int(key in templates),repeat=int(key in seen),valid=int(bool(key and r.get('valid'))),
                                  anchored=int(bool(specific&out)),eligible=int(bool(specific)),truncated=int(r.get('status')!='complete'))
                seen.add(key)
        assert counts['turns']==131
        report[tag]=dict(**counts,distinct=len(text),top10=sum(v for k,v in text.most_common(10)))
        print(tag,report[tag])
    write(root/'metrics.json',report)
if __name__=='__main__':run(sys.argv[1:])
