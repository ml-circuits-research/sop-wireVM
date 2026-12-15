"""Time 1,000 distinct memory examples that actually use both tools. No text realization."""
import time,json
from planner import Model,memory,source,hit,label,root,roles

start=time.perf_counter()
rows=list(source())
blocked={(p,q) for _,s,p,q,_ in rows+list(roles()) if s!='train'}
model=Model(names=['tool.ctx-find','tool.halt'],seed=1)
prepare=time.perf_counter()
seen=set()
scanned=0
for name,split,past,cur,gold in rows:
    if split!='train' or (past,cur) in blocked or (past,cur) in seen:
        continue
    scanned+=1
    vm=memory(past,cur)
    calls=label(vm,gold)
    if calls and len(calls)==2:
        pairs=model.examples(vm,calls)
        assert len(pairs)==2 and hit(vm,gold)
        seen.add((past,cur))
    if len(seen)==1000:
        break
end=time.perf_counter()
assert len(seen)==1000
timing=dict(examples=len(seen),scanned=scanned,load_all_cached_s=round(prepare-start,2),
            search_execute_encode_s=round(end-prepare,2),total_s=round(end-start,2))
print(timing)
(root/'timing.json').write_text(json.dumps(timing,indent=2)+'\n')
