"""Validate E23 invariants with the dataset checkout. No accelerator or parser needed."""
from study import root,topics,examples,domains,contextual
from score import key
from probes import panel
import json
def check():
    names=topics()
    assert len(set(names))==len(names)==64
    rows=list(examples(domains+('dialog',)))
    assert len(rows)==1216
    assert {k for d,k,_,_ in rows if d=='dialog'}==set(names[:32])
    pairs={tuple(t['circuits']) for d,k,uid,ts in rows if d=='objects' for t in ts if t['role']=='assistant'}
    for d,k,uid,ts in rows:
        if d=='dialog':
            assert all((c,) in pairs for c in ts[-1]['circuits'])
    modified=0
    for (d,k,uid,ts),(d2,k2,uid2,ss) in zip(rows,contextual(rows),strict=True):
        assert (d,k,uid)==(d2,k2,uid2) and ts==ss[-len(ts):]
        if ts!=ss:
            assert k in names[:32] and len(ts)==2 and len(ss)==4
            modified+=1
    assert modified==272,modified
    prompts={t['text'] for _,_,_,ts in rows for t in ts[::2]}
    assert list(panel())==json.loads((root/'panel.json').read_text())
    assert not prompts & {p['user'] for p in panel()}
    text='@a syntax.nominal head="ball"\n@b syntax.nominal head="cake"\n@c syntax.coordination conjunct=$a conjunct=$b'
    assert key(text)==key(text.replace('@a','@xyz').replace('$a','$xyz'))
    assert key(text)!=key(text.replace('=$a conjunct=$b','=$b conjunct=$a'))
    assert key(text,True)==key(text.replace('ball','apple'),True) and key(text)!=key(text.replace('ball','apple'))
    print(len(rows),'training items,',modified,'modified histories,',len(list(panel())),'probes')
if __name__=='__main__':check()
