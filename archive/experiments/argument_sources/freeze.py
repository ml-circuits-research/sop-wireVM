"""Run the public, prefix-only candidate before opening the reference ledger."""
import json
from multiprocessing import get_context
from dataclasses import asdict
import torch
from menu_audit import HERE,OUT,source,read,load,sha,BASE,networks,Interpreter
from wirevm.tools.argument_sources import Dialogue,LANGUAGE


def rollout(name):
    prefix = []
    rows = []
    active = False
    for i,(text,obs) in enumerate(dialogues[name]):
        prefix.append((text,syntax[text],obs))
        if i%2:
            active |= bool(obs)
            continue
        if active:
            decision = candidate.propose(prefix)
            p = decision.projection
            record = dict(key=[name,i],move=p.movement)
            if p.contract:
                record.update(method=p.contract.name,base=p.values,full=p.complete,
                              extra={k:asdict(v) for k,v in decision.extra.items()},
                              complete=decision.complete)
            rows.append(record)
    return rows


def freeze(split):
    global dialogues,syntax,candidate
    schema,ds = source(split)
    syntax,info = read(ds)
    assert info==load(HERE/(split+'.json'))['inputs']
    dialogues = dict(ds)
    candidate = Dialogue(Interpreter(schema,BASE,*networks(),year=2019),schema)
    rows = []
    with get_context('fork').Pool(12) as pool:
        for batch in pool.imap(rollout,dialogues,chunksize=10):
            rows.extend(batch)
    raw = json.dumps(rows,separators=(',',':')).encode()
    (OUT/(split+'-moves.json')).write_bytes(raw)
    return dict(sha256=sha(raw),turns=len(rows),updated=sum(bool(r.get('extra')) for r in rows))


if __name__=='__main__':
    torch.set_num_threads(1)
    data = dict(protocol=sha((HERE/'protocol.md').read_bytes()),language=sha(LANGUAGE.read_bytes()),
                code=sha((HERE.parents[1]/'wirevm/tools/argument_sources.py').read_bytes()))
    for split in ('dev','test'):
        data[split] = freeze(split)
        print(split,data[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(data,indent=2)+'\n')
