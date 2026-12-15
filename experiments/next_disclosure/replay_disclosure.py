"""Apply both exported networks directly to each observed prefix of syntax readings."""
from time import monotonic
import json
import torch
from acquisition import HERE,ENTRY,HELD,load,corpus,Readings,sha
from score_disclosure import HEAD,rows_from
from wirevm.tools.disclosure import Orientation


if __name__=='__main__':
    torch.set_num_threads(1)
    models = HERE.parents[1]/'models/toolVSS'
    first = models/'destination.npz'
    second = models/'disclosure.npz'
    assert sha(first.read_bytes())==load(ENTRY/'fit.json')['fits']['anticipation']['sha256']
    assert sha(second.read_bytes())==load(HERE/'fit.json')['models']['prefix']['sha256']
    reader = Readings('rvss')
    report = dict(bytes=first.stat().st_size+second.stat().st_size,panels={})
    for split in HELD:
        schema,ds = corpus(split)
        model = Orientation(schema,first,second)
        rows = rows_from('next-disclosure-'+split,load(HERE/'results.json')['results'][split]['manifest'],HEAD)
        keys = {str(i) if split=='soda' else n:t for i,(n,t) in enumerate(ds)}
        diff = 0
        start = monotonic()
        for r in rows:
            prefix = keys[r['dialogue']][:r['turn']+1]
            method,now,role = model.locate([reader.known[s] for s,_ in prefix])
            j = r['direction']
            contract = model.catalog.methods[j] if j>=0 else None
            expected = (contract.name if contract else None,bool(r['ready']),
                        contract.required[r['prefix']] if r['prefix']>=0 else None)
            diff += (method,now,role)!=expected
        report['panels'][split] = dict(rows=len(rows),differences=diff,seconds=round(monotonic()-start,2))
        print(split,report['panels'][split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
