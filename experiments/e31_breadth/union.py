"""Check the missing E31 targets using exact SOP literals. Leave the matched vocabulary untouched."""
from select_wiki import work,root,vocab,json
from wirevm import reading,assistant as a
from wirevm.sop import parse
from prepare_mix import encode
if __name__=='__main__':
    known=reading.store().known
    values=json.loads((work/'missing.json').read_text())
    expanded={**vocab,**dict.fromkeys(sorted(values),1)}
    before=a.Codec(reading.declared_schema(),vocab,None,build_book=False)
    after=a.Codec(reading.declared_schema(),expanded,None,build_book=False)
    assert list(before.symbols)==list(after.symbols[:len(before.symbols)])
    count=0
    for _,title,ans,src,q in json.loads((work/'candidates.json').read_text()):
        if not known[q] or not known[ans]:continue
        if not any(v in values for w in parse(known[ans]) for _,v in w.strings()):continue
        ts=[dict(role=r,texts=[t],text=t,circuits=[known[t]]) for r,t in [('user',q),('assistant',ans)]]
        if encode(before,ts) is None:
            assert encode(after,ts) is not None
            count+=1
    assert count==5674
    result=dict(initial=len(vocab),expanded=len(expanded),recovered_targets=count)
    (work/'expanded-vocab.json').write_text(json.dumps(expanded))
    (root/'union.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
