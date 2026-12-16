"""New held-out comparison with the same typed alternatives and the same scripted customer."""
import json,time
from functools import partial
from concurrent.futures import ThreadPoolExecutor
from wording_test import DEST,Readings,test
from course import run
import reference


if __name__=='__main__':
    tasks=test()
    texts=sorted({s[k] for t in tasks for s in t.turns for k in ('text','reply') if k in s})
    inputs=dict(zip(texts,Readings('rvss').read(texts,jobs=8),strict=True))
    print('test',len(inputs),'missing',sum(not x for x in inputs.values()))
    (DEST/'inputs.json').write_text(json.dumps(inputs))
    system=reference.SYSTEM.replace('Use stop only\nif the request cannot be handled.',
        'Use stop if there is no request to edit or if the request cannot be handled. '
        'The menu offers all words as possible names. Only use the name actually requested.')
    choose=partial(reference.choose,system=system)
    reference.CACHE=DEST/'reference'
    reference.CACHE.mkdir(exist_ok=True)
    start=time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=[]
        for i,row in enumerate(pool.map(lambda t:run(t,inputs,choose),tasks),1):
            rows.append(row)
            if i%8==0:
                print(i,round(time.monotonic()-start,1),'s',flush=True)
    (DEST/'reference.json').write_text(json.dumps(rows))
