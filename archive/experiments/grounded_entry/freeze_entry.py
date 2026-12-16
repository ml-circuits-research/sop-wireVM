"""Materialize the observations for each arm. Do not read the reference until scoring."""
from dataclasses import astuple
from datetime import date,timedelta
import json
from multiprocessing import get_context
import torch
from observe import HERE,OUT,MODEL,PLAN,LANGUAGE,load,sha
from menu_audit import BASE,networks,Interpreter,read,source
from wirevm.reading import Readings
from wirevm.tools.argument_sources import Dialogue
from wirevm.tools.catalog_model import CatalogModel
from wirevm.tools.operation_path import PathPolicy
from wirevm.tools.entry_evidence import EntryEvidence
from outcomes import fetch

WEIGHTS = MODEL.with_name('destination.npz')
ENTRY = HERE.parent/'first_operation'
SPLITS = ('dev','test','soda')
ARMS = ('previous','calendar','names','both','filtered')
DAYS = 28


def step_record(prefix,active):
    movement = -1
    if active:
        local = policy.dialogue.propose(prefix)
        movement = local.projection.movement
        if movement==0:
            return dict(move=movement)
    if movement in (-1,1):
        projection = policy.global_projection(prefix)
        if projection is None:
            return dict(move=movement)
        contract,values = projection.contract,projection.values
    else:
        contract,values = local.projection.contract,local.values
    calendar,names,stable = evidence.read(prefix,contract,values)
    shifted = control.read(prefix,contract,values)[0]
    def witnesses(table):
        return {k:astuple(v) for k,v in sorted(table.items())}
    return dict(move=movement,method=contract.name,base=values,calendar=witnesses(calendar),
                names=witnesses(names),stable=witnesses(stable),shifted=witnesses(shifted))


def project(n):
    prefix = []
    active = False
    rows = []
    for i,(text,call) in enumerate(ds[n]):
        if i%2:
            if text is not None:
                prefix.append((text,syntax[text],call))
            active |= bool(call)
            continue
        prefix.append((text,syntax[text],None))
        rows.append(step_record(prefix,active))
    return n,rows


def prepare(split):
    global ds,syntax,policy,evidence,control
    table = load(HERE/'table.json')
    assert table['protocol']==PLAN and sha(MODEL.read_bytes())==table['sha256']
    assert table['language']==sha(LANGUAGE.read_bytes())
    assert sha(WEIGHTS.read_bytes())==load(ENTRY/'replay.json')['sha256']
    if split=='soda':
        panel = load(ENTRY/'social.json')['readings']
        schema = source('test')[0]
        old = load(HERE.parent/'e75_persona/sample.json')
        ds = {row['uid']:[(row['text'],None),(None,None)] for row in fetch('persona-sample',old['sha'])}
        assert len(ds)==5000 and sha(json.dumps(list(ds.items())).encode())==panel['panel']
        reader = Readings('rvss')
        syntax = {t[0][0]:reader.known[t[0][0]] for t in ds.values()}
        assert sha(json.dumps([syntax[t[0][0]] for t in ds.values()]).encode())==panel['readings']
    else:
        schema,series = source(split)
        syntax,meta = read(series)
        ds = dict(series)
        assert meta==load(ENTRY/(split+'.json'))['readings']
    origin = date.fromisoformat(table['origin'])
    machine = Interpreter(schema,BASE,*networks(),year=origin.year)
    policy = PathPolicy(schema,CatalogModel.load(WEIGHTS),Dialogue(machine,schema))
    evidence = EntryEvidence(schema,machine.codec,MODEL,origin=origin)
    control = EntryEvidence(schema,machine.codec,MODEL,origin=origin+timedelta(days=DAYS))
    with get_context('fork').Pool(12) as pool:
        rows = list(pool.imap(project,ds,chunksize=10))
    blob = json.dumps(rows,separators=(',',':')).encode()
    (OUT/(split+'.json')).write_bytes(blob)
    return dict(dialogues=len(rows),turns=sum(len(r) for _,r in rows),sha256=sha(blob))


if __name__=='__main__':
    torch.set_num_threads(1)
    info = dict(protocol=PLAN,arms=ARMS,weights=sha(WEIGHTS.read_bytes()),
                table=sha(MODEL.read_bytes()),clock_shift_days=DAYS)
    for s in SPLITS:
        info[s] = prepare(s)
        print(s,info[s],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(info,indent=2)+'\n')
