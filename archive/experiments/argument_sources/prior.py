"""Could the missing value be proposed before the archived system confirmed it?"""
from collections import Counter
from multiprocessing import get_context
import json
import torch
from menu_audit import HERE,OUT,source,read,load,BASE,networks,Interpreter,contracts
from scorecard import verified
from wirevm.tools.argument_sources import Sources
from wirevm.tools.discourse import surface


def before(record):
    n,i = record['key']
    c = methods[tuple(record['method'])]
    turns = dialogues[n]
    prefix = [(s,syntax[s],obs) for s,obs in turns[:i-1]]
    p = machine.bind(prefix,c)
    marks = []
    for k,item in record['extra'].items():
        value = item['value']
        supplied = p.values.get(k)==value
        available = any(a.value==value for a in p.grid[k])
        pair = src.polarity(prefix,c.service,k) if (c.service,k) in src.keys else None
        earlier = bool(pair and pair.value==value)
        mentioned = any(src.keys.get((c.service,k),set()).intersection(surface(t)) for t,_,_ in prefix[::2])
        declared = src.defaults[c.name].get(k)==value
        quantity = item['kind']=='quantity' and any(
            src.quantity(c.service,k,text,sop)==value for text,sop,_ in prefix[::2])
        marks.append((item['kind'],supplied,available,earlier,declared,quantity,mentioned))
    return marks


def diagnostic(split):
    global machine,methods,src,syntax,dialogues
    schema,ds = source(split)
    dialogues = dict(ds)
    syntax,_ = read(ds)
    machine = Interpreter(schema,BASE,*networks(),year=2019)
    methods = {c.name:c for c in contracts(schema)}
    src = Sources(schema)
    moves = verified(OUT/(split+'-moves.json'),load(HERE/'frozen.json')[split])
    changed = [r for r in moves if r.get('extra')]
    with get_context('fork').Pool(8) as pool:
        trace = pool.map(before,changed)
    result = {}
    for r,marks in zip(changed,trace,strict=True):
        n,i = r['key']
        target = dialogues[n][i+1][1]
        args = r['base'] | {k:e['value'] for k,e in r['extra'].items()}
        if not r['complete'] or not target or list(target[0])!=r['method'] or args!=target[1]:
            continue
        assert len(marks)==1
        kind,assigned,available,earlier,declared,quantity,mentioned = marks[0]
        for name in [kind,'total']:
            result.setdefault(name,Counter()).update(
                gains=1,assigned=assigned,in_grid=available,earlier_witness=earlier,default_match=declared,
                user_quantity=quantity,user_mention=mentioned,unexplained=not (available or earlier or declared or quantity))
    assert result['total']['gains']==load(HERE/'results.json')[split]['exact']['gained']
    return result


if __name__=='__main__':
    torch.set_num_threads(1)
    record = {s:diagnostic(s) for s in ('dev','test')}
    print(record)
    (HERE/'prior.json').write_text(json.dumps(record,indent=2)+'\n')
