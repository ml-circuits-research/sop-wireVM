"""Add the excluded articles using the actual SOP literal values, including hyphenated strings."""
from publish import publish
from select_wiki import work,root,json,vocab
from wirevm import reading,assistant as a
from wirevm.sop import parse
from prepare_mix import encode
from collections import defaultdict
import os
def run():
    spa=reading.Readings('spacy-direct').known
    missing=[t for t,s in spa.items() if not s]
    assert len(missing)==7
    recovered={}
    for reader in ('rvss','brainvss'):
        pending=[t for t in missing if t not in recovered]
        if pending:
            for t,c in zip(pending,reading.Readings(reader).read(pending),strict=True):
                if c:recovered[t]=(reader,c)
    print('fallbacks',len(recovered),flush=True)
    sources=json.loads((work/'provenance.json').read_text())
    values=json.loads((work/'missing.json').read_text())
    initial=a.Codec(reading.declared_schema(),vocab,None,build_book=False)
    additions=set()
    groups=defaultdict(list)
    for label,title,ans,(page,url,history),q in json.loads((work/'candidates.json').read_text()):
        if spa[ans] and not any(v in values for w in parse(spa[ans]) for _,v in w.strings()):continue
        mode='spacy-direct'
        if not spa[ans]:
            if ans not in recovered:continue
            mode,c=recovered[ans]
        else:c=spa[ans]
        ts=[dict(role=r,texts=[s],text=s,circuits=[x]) for r,s,x in [('user',q,spa[q]),('assistant',ans,c)]]
        if mode=='spacy-direct' and encode(initial,ts) is not None:continue
        full={v for w in parse(spa[q]) for _,v in w.strings()[:a.MAX_COPY]}
        additions.update(v for w in parse(c) for _,v in w.strings() if v not in vocab and v not in full)
        groups[label,mode].append((str(page),title,url,history,sources[str(page)],ts))
    assert set(values)<=additions
    expanded={**vocab,**dict.fromkeys(sorted(additions),1)}
    final=a.Codec(reading.declared_schema(),expanded,None,build_book=False)
    summary={}
    for (label,mode),entries in sorted(groups.items()):
        assert all(encode(final,row[-1]) is not None for row in entries)
        name=f'breadth-{label}-{mode}-v2'
        summary[name]=publish(name,entries,mode)
    assert sum(v['train_items'] for v in summary.values())==5674+len(recovered)
    (work/'complete-vocab.json').write_text(json.dumps(expanded))
    (root/'additional.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('inventory',len(expanded),flush=True)
if __name__=='__main__':run()
