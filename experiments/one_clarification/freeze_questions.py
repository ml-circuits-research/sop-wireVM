"""Reconstruct single gaps before looking up any expected replies."""
from dataclasses import asdict
from datetime import date
import json
from multiprocessing import get_context
import torch

import freeze_boundary as f
from opportunity import HERE,DATA,PREV,nominations,source,sha,load,contracts
from freeze_contract import data,SPLITS
from wirevm.tools.entry_evidence import GroundedPolicy
from wirevm.tools.contract_grounding import ContractPolicy,ContractGrounding,Votes
from wirevm.tools.operation_clarification import gap,Offers,OneChoice

PLAN = sha((HERE/'protocol.md').read_bytes())
TABLE = HERE.parents[1]/'models/toolVSS/unassigned-relations.zip'


def setup(split):
    global ds,syntax,methods,policy,offers
    if split=='soda':
        schema,ds,syntax = data(split)
        origin = date.fromisoformat(load(f.PREV/'table.json')['origin'])
        machine = f.Interpreter(schema,f.BASE,*f.networks(),year=origin.year)
        core = f.PathPolicy(schema,f.CatalogModel.load(f.WEIGHTS),f.Dialogue(machine,schema))
        names = f.EntryEvidence(schema,machine.codec,f.MODEL,origin=origin)
    else:
        f.init(split)
        schema = source(split)[0]
        ds,syntax,core,names = f.ds,f.syntax,f.policy,f.evidence
    methods = {c.name:c for c in contracts(schema)}
    offers = Offers(schema)
    assert sha(TABLE.read_bytes())==load(PREV/'residual.json')['sha256']
    policy = ContractPolicy(GroundedPolicy(core,names,filtered=True),ContractGrounding(schema,Votes.load(TABLE)))


def project(item):
    name,preds = item
    history = []
    questions = []
    turns = ds[name]
    for i,pred in enumerate(preds):
        text,obs = turns[2*i]
        history.append((text,syntax[text],obs))
        if pred and len(set(methods[pred[0]].required)-pred[1].keys())==1:
            d = policy.propose(history)
            g = gap(d)
            assert g and g.method==pred[0] and dict(g.assigned)==pred[1]
            pending = OneChoice(offers)
            offer = pending.ask(history,d)
            if offer:
                key,menu = offer
                assert pending.reply(history,key,None) is None
                for option in menu.options:
                    s = OneChoice(offers)
                    k,offered = s.ask(history,d)
                    assert offered==menu
                    assert s.reply(history,k,option.value)==(g.method,pred[1]|{g.role:option.value})
            questions.append([2*i,g.role,asdict(offer[1]) if offer else None])
        reply,obs = turns[2*i+1]
        if reply is not None:
            history.append((reply,syntax[reply],obs))
    return name,questions


if __name__=='__main__':
    torch.set_num_threads(1)
    frozen = dict(protocol=PLAN,parent=sha((PREV/'frozen.json').read_bytes()),table=sha(TABLE.read_bytes()))
    for split in SPLITS:
        setup(split)
        items = list(nominations(split))
        with get_context('fork').Pool(12) as pool:
            rows = list(pool.imap(project,items,chunksize=10))
        blob = json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
        (DATA/(split+'.json')).write_bytes(blob)
        gaps = [q for _,all_ in rows for _,_,q in all_]
        frozen[split] = dict(sha256=sha(blob),dialogues=len(rows),gaps=len(gaps),
                             offers=sum(bool(q) for q in gaps),branches=sum(len(q['options']) for q in gaps if q))
        print(split,frozen[split],flush=True)
    (HERE/'frozen.json').write_text(json.dumps(frozen,indent=2)+'\n')
