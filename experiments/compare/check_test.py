"""Check the frozen denominators before inference."""
from collections import Counter
from evaluate import tests
from recipes import reserved
counts=Counter()
for mixed,groups in tests('typed'):
    if mixed:
        counts['dialogues']+=len(groups)
        continue
    for g in groups:
        for r in g:
            if r.get('example')=='context':continue
            counts['supplements' if 'module' in r else 'ordinary']+=1
            counts.update(set(reserved(r)))
print(dict(counts))
