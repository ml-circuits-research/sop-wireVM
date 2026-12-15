"""Use the existing binder on recorded training methods to flag roles already assigned."""
from datetime import date
import json
from multiprocessing import get_context
import torch
import count_relations as counts
from freeze_entry import BASE,Interpreter,networks,EntryEvidence,source,read,load,sha
from wirevm.tools.discourse import contracts
from wirevm.tools.contract_grounding import Relations,Votes
from binder import side

HERE = counts.HERE
RESIDUAL = counts.MODEL.with_name('unassigned-relations.zip')
DESIGN = sha((HERE/'residual.md').read_bytes())


def active(item):
    n,turns = item
    last = None
    history = []
    uses = []
    assigned = []
    for text,obs in turns:
        if obs:
            method,args,_ = obs
            if method[0]!=last:
                c = methods[method]
                signals = match.candidates(history,c)
                uses.append((signals,args))
                if signals:
                    p = machine.bind(history,c)
                    calendar,_,stable = table.read(history,c,p.values)
                    filled = p.values.keys()|calendar.keys()|stable.keys()
                    signals = {k:v for k,v in signals.items() if k not in filled}
                assigned.append((signals,args))
            last = method[0]
        history.append((text,syntax[text],obs))
    return side(n),uses,assigned


if __name__=='__main__':
    torch.set_num_threads(1)
    schema,series = source('train')
    syntax,meta = read(series)
    prev = load(counts.ENTRY/'table.json')
    assert meta==prev['reader'] and sha(counts.TABLE.read_bytes())==prev['sha256']
    methods = {c.name:c for c in contracts(schema)}
    match = Relations(schema)
    origin = date.fromisoformat(prev['origin'])
    machine = Interpreter(schema,BASE,*networks(),year=origin.year)
    table = EntryEvidence(schema,machine.codec,counts.TABLE,origin=origin)
    original,remaining = Votes(),Votes()
    with get_context('fork').Pool(12) as pool:
        for half,uses,residual in pool.imap(active,series,chunksize=16):
            original.observe(half,uses)
            remaining.observe(half,residual)
    assert list(original.rows())==list(Votes.load(counts.MODEL).rows())
    rows = counts.store(remaining,RESIDUAL)
    report = dict(protocol=DESIGN,parent=counts.PLAN,sha256=sha(RESIDUAL.read_bytes()),
                  bytes=RESIDUAL.stat().st_size,votes=sum(r[-1] for r in rows),relations=len(remaining.counts))
    (HERE/'residual.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
    for relation in sorted(remaining.counts):
        print(relation,remaining.support(relation,None))
