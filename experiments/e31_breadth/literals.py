"""Independently reconstruct E31 output coverage using the actual slots and copy limit."""
from collections import Counter
from select_wiki import root,work,vocab,json
from wirevm import reading,assistant as a
from wirevm.sop import parse
import re
def check():
    known=reading.store().known
    data=json.loads((work/'candidates.json').read_text())
    rejected=json.loads((root/'rejected.json').read_text())
    folded={w.casefold() for w in vocab}
    counts=Counter()
    missing=Counter()
    samples={}
    for _,t,ans,src,q in data:
        if not known[q] or not known[ans]:
            counts['reader']+=1
            continue
        source=[[v for _,v in w.strings()] for w in parse(known[q])]
        copy={v for s in source for v in s[:a.MAX_COPY]}
        full={v for s in source for v in s}
        target=[v for w in parse(known[ans]) for _,v in w.strings()]
        absent=[v for v in target if v not in vocab]
        gaps=[v for v in absent if v not in copy]
        counts['target_literals']+=len(target)
        if not gaps:
            counts['accepted']+=1
            if absent:counts['accepted_using_context']+=1
            continue
        counts['excluded']+=1
        missing.update(gaps)
        counts['unknown_occurrences']+=len(gaps)
        if all(v in full for v in gaps):counts['copy_limit_only']+=1
        if all(v.casefold() in folded or v.casefold() in {s.casefold() for s in copy} for v in gaps):counts['case_only']+=1
        if all('-' in v for v in gaps):counts['hyphen_only']+=1
        if all(v in t.split() for v in gaps):counts['title_only']+=1
        if len(samples)<20:samples[t]=[q,ans,gaps]
    print(counts,len(missing),missing.most_common(12),flush=True)
    print(list(samples.values())[:5],flush=True)
    assert counts['excluded']==rejected['unknown_target'] and counts['reader']==rejected['missing']
    stats=dict(counts,distinct_missing=len(missing),vocabulary=len(vocab),after_union=len(vocab)+len(missing))
    (root/'coverage.json').write_text(json.dumps(stats,indent=2)+'\n')
    (work/'missing.json').write_text(json.dumps(missing))
if __name__=='__main__':check()
