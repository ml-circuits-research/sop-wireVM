"""How much room does the shipped selector have to escape common social formulas?"""
from collections import Counter
import json
from audit import inputs,replies,prev,root,norm,write

def run():
    common=set(replies())
    counts=Counter()
    unique=set()
    for panel in ('short','long','fresh'):
        data=json.loads((prev/f'wave-22/{panel}-brief-selector.json').read_text())
        for u,r in zip(inputs(panel),data,strict=True):
            if u['group']!='social':continue
            pool=[norm(option['text']) for option in r['search']['options']]
            assert pool[r['search']['selected']]==norm(r['text'])
            unique.update(pool)
            counts.update(turns=1,options=len(pool),in_brief=sum(reply in common for reply in pool),
                          selected_in_brief=int(norm(r['text']) in common),
                          only_brief=int(all(reply in common for reply in pool)),
                          none_brief=int(all(reply not in common for reply in pool)))
    result=dict(counts,distinct=len(unique))
    assert result['turns']==131 and result['selected_in_brief']==119
    write(root/'candidates.json',result)
    print(result)
if __name__=='__main__':run()
