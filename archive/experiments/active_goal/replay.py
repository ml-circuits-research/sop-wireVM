"""Verify exported CPU models on prefixes of independently loaded reader outputs."""
from time import monotonic
import json
import numpy as np
import torch

from paths import HERE,load,sha,corpus
from measure import rows_from,HEAD,HELD
from survey import estimator
from acquisition import Readings
from wirevm.tools.active_goal import Continuity,consider


if __name__=='__main__':
    torch.set_num_threads(1)
    directory = HERE.parents[1]/'models/toolVSS'
    path = directory/'continuity.npz'
    assert sha(path.read_bytes())==load(HERE/'fit.json')['models']['history']['sha256']
    network = Continuity.load(path)
    reader = Readings('rvss')
    report = dict(bytes=sum((directory/(k+'.npz')).stat().st_size for k in
                            ('destination','disclosure','continuity')),panels={})
    for split in HELD:
        schema,ds = corpus(split)
        episodes = {str(i) if split=='soda' else n:t for i,(n,t) in enumerate(ds)}
        inspector = estimator(schema,None)
        rows = rows_from('active-goal-'+split,load(HERE/'results.json')['results'][split]['manifest'],HEAD)
        differences = 0
        starts = monotonic()
        for r in rows:
            prefix = [reader.known[s] for s,_ in episodes[r['dialogue']][:r['turn']+1]]
            result = consider(inspector,network,prefix)
            reference = bool(r['native_ask'] and np.int32(r['native_history']).view(np.float32)>=0)
            differences += int(result.proposed!=reference)
            if result.proposed:
                without = consider(inspector,network,prefix,[result.destination[0]])
                assert not without.proposed and without.destination==result.destination
        report['panels'][split] = dict(n=len(rows),differences=differences,seconds=round(monotonic()-starts,2))
        print(split,report['panels'][split],flush=True)
    (HERE/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
