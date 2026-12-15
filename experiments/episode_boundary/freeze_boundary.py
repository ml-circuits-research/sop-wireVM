"""Hold user input and predicted movement fixed. Vary the scope of the catalog and binder."""
from datetime import date
import json
from multiprocessing import get_context
from pathlib import Path
import torch

from freeze_entry import (source,read,load,sha,HERE as PREV,OUT as STORE,MODEL,WEIGHTS,
                          PLAN,BASE,networks,Interpreter,EntryEvidence,PathPolicy,CatalogModel,Dialogue)

HERE = Path(__file__).resolve().parent
OUT = STORE.parent/'episode-boundary'
DESIGN = sha((HERE/'protocol.md').read_bytes())
SCOPES = {'full':(False,False),'split':(True,False),'recent':(True,True),'bind':(False,True)}
ARMS = tuple(SCOPES)


def raw(split):
    original = (STORE/(split+'.json')).read_bytes()
    assert load(PREV/'frozen.json')[split]['sha256']==sha(original)
    return json.loads(original)


def pack(projection,prefix):
    if projection is None:
        return None
    contract = projection.contract
    clock,_,stable = evidence.read(prefix,contract,projection.values)
    return [list(contract.name),projection.values|{k:a.value for k,a in (clock|stable).items()}]


def previous(row):
    if 'method' not in row:
        return None
    extra = {k:w[0] for k,w in (row['calendar']|row['stable']).items()}
    return [row['method'],row['base']|extra]


def generate(item):
    n,steps = item
    history = []
    predictions = []
    for j,(text,call) in enumerate(ds[n]):
        history.append((text,syntax[text],call))
        if j%2 or steps[j//2]['move']!=1:
            continue
        assert machine.direction(history)[0]==1
        choices = []
        for dest,bind in SCOPES.values():
            p = policy.global_projection(history,recent_destination=dest,recent_binding=bind)
            choices.append(pack(p,history))
        assert choices[0]==previous(steps[j//2])
        predictions.append([j,choices])
    return [n,predictions]


def init(split):
    global ds,syntax,policy,evidence,machine
    table = load(PREV/'table.json')
    assert table['protocol']==PLAN and sha(MODEL.read_bytes())==table['sha256']
    assert sha(WEIGHTS.read_bytes())==load(PREV/'frozen.json')['weights']
    schema,series = source(split)
    syntax,info = read(series)
    assert info==load(PREV.parent/'first_operation'/(split+'.json'))['readings']
    ds = dict(series)
    origin = date.fromisoformat(table['origin'])
    machine = Interpreter(schema,BASE,*networks(),year=origin.year)
    policy = PathPolicy(schema,CatalogModel.load(WEIGHTS),Dialogue(machine,schema))
    evidence = EntryEvidence(schema,machine.codec,MODEL,origin=origin)


if __name__=='__main__':
    torch.set_num_threads(1)
    output = dict(protocol=DESIGN,scopes=SCOPES,previous=sha((PREV/'frozen.json').read_bytes()))
    for split in ('dev','test'):
        init(split)
        with get_context('fork').Pool(12) as pool:
            rows = list(pool.imap(generate,raw(split),chunksize=8))
        data = json.dumps(rows,separators=(',',':'),sort_keys=True).encode()
        (OUT/(split+'.json')).write_bytes(data)
        output[split] = dict(sha256=sha(data),departures=sum(len(p) for _,p in rows))
        print(split,output[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(output,indent=2)+'\n')
