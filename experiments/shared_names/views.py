"""Cache genuine readings for shadow surfaces. Keep the unmodified history separately."""
import json
from time import perf_counter
from train_names import PLAN,OUT,HERE,sha
from wirevm.tools.shared_names import SharedNames
from wirevm.reading import Readings
from freeze_contract import data,SPLITS


def names():
    meta = json.loads((HERE/'training.json').read_bytes())
    assert meta['protocol']==PLAN
    assert meta['substitution']==sha((HERE/'substitution.md').read_bytes())
    raw = (OUT/'names.csv').read_bytes()
    assert meta['sha256']==sha(raw)
    return SharedNames.load(raw)


if __name__=='__main__':
    table = names()
    reader = Readings('rvss')
    start = perf_counter()
    result = dict(train=sha((HERE/'training.json').read_bytes()),reader=reader.cache_key)
    for split in SPLITS:
        schema,ds,syntax = data(split)
        user = {text for turns in ds.values() for text,_ in turns[::2]}
        revised = sorted({table.apply(s,edits) for s in user if (edits:=table.edits(s,syntax[s],0))})
        print(split,len(user),len(revised),flush=True)
        values = reader.read(revised,jobs=12,chunk=800)
        raw = json.dumps(dict(zip(revised,values,strict=True)),separators=(',',':')).encode()
        (OUT/(split+'-readings.json')).write_bytes(raw)
        result[split] = dict(user=len(user),alternate=len(revised),invalid=sum(not v for v in values),sha256=sha(raw))
        print(result[split],round(perf_counter()-start,2),flush=True)
    (HERE/'views.json').write_text(json.dumps(result,indent=2)+'\n')
