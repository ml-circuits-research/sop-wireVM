"""Recover support for every local operation, separating diagnosis from actual proposals."""
from collections import Counter
from multiprocessing import get_context
from pathlib import Path
import json
import os
import torch

from distribution import BASE,networks
from binder import observations
from online import open_session
from prefixes import source,read,sha
from wirevm.tools.projected_turn import Interpreter
from wirevm.tools.discourse import contracts

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['AUDITDATA'])
ORIGINAL = HERE.parent/'trajectory/reader-audit.json'
REVISION = HERE.parent/'revisable_state'


def load(path):
    return json.loads(path.read_bytes())


def prepare(n):
    turns = dialogues[n]
    results = []
    for i,menu,state in observations(turns,syntax,original.methods,original.lexicon,original.codec):
        call = turns[i+1][1]
        if not call or menu[0].service!=call[0][0]:
            continue
        key,target,_ = call
        c = library[key]
        old = {k:('field' if v in state.links.get(k,{}) else
                  'other' if any(v in seen for seen in state.links.values()) else 'absent')
               for k,v in target.items()}
        prefix = [(s,syntax[s],info) for s,info in turns[:i+1]]
        grid = machine.bind(prefix,c).grid
        cur = {k:('field' if any(a.value==v for a in grid[k]) else
                  'other' if any(a.value==v for cells in grid.values() for a in cells) else 'absent')
               for k,v in target.items()}
        results.append((n,i,old,cur))
    return results


def audit(split):
    global original,machine,dialogues,syntax,library
    schema,ds = source(split)
    syntax,info = read(ds)
    original = open_session(BASE,schema,2019)
    machine = Interpreter(schema,BASE,*networks(),year=2019)
    dialogues = dict(ds)
    library = {c.name:c for c in contracts(schema)}
    rows = []
    with get_context('fork').Pool(12) as pool:
        for batch in pool.imap(prepare,dialogues,chunksize=12):
            rows.extend(batch)
    path = OUT/(split+'-support.json')
    path.write_text(json.dumps(rows,separators=(',',':')))
    data = dict(sha256=sha(path.read_bytes()),inputs=info,local=len(rows))
    for j,label in [(2,'original'),(3,'current')]:
        fields = Counter(k for r in rows for k,v in r[j].items() if v!='field')
        missing = sum(any(v!='field' for v in r[j].values()) for r in rows)
        absent = sum('absent' in r[j].values() for r in rows)
        data[label] = dict(missing=missing,absent=absent,fields=dict(fields.most_common()))
    if split=='test':
        assert data['original']['fields']==load(ORIGINAL)['missing_fields']
        assert data['local']==3678
    print(split,data['local'],[(k,data[k]['missing'],data[k]['absent']) for k in ('original','current')],flush=True)
    (HERE/(split+'.json')).write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':
    torch.set_num_threads(1)
    for name in ('test','dev'):
        audit(name)
