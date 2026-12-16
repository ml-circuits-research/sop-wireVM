"""Keep all nonlexical model inputs fixed. One isolated process per vocabulary."""
import argparse
from collections import defaultdict
import json
from multiprocessing import get_context
from types import SimpleNamespace
import torch

from hidden import q,HERE,STORE,PARENT,selector
from transition_scores import sealed
from pack_transitions import arrays
from learn_transition import tensors
from wirevm.tools import argument_sources as args,entry_lexicon as lex
from wirevm.tools.contract_grounding import ContractGrounding
from wirevm.tools.language_core import TABLE,inventory,ROWS

PLAN = q.sha((HERE/'protocol.md').read_bytes())


def original(groups):
    return {'terms':groups,'digits':{w:i for i,w in enumerate(groups['units'])} |
            {w:i*10 for i,w in enumerate(groups['tens'],2)}}


def profiles():
    full = inventory()
    tests = {'full':full,'none':inventory(scopes=set()),'closed':inventory(scopes={'closed'}),
             'no_compounds':inventory(scopes={'closed','open','service'}),
             'no_service':inventory(scopes={'closed','open'})}
    tests.update({'without_'+k:inventory(exclude=(k,)) for k in full})
    for k in ('lower','upper','generic'):
        tests['no_service_'+k] = full | {k:tests['no_service'][k]}
    return {k:original(v) for k,v in tests.items()}


def install(profile):
    # Pool workers receive separate copies. Preserve references imported by the tools.
    words = profile['terms']
    assert set(words)==set(inventory())
    args.NUMBERS.clear()
    args.NUMBERS.update(profile['digits'])
    args.VOC.update({k:frozenset(v) for k,v in words.items()})
    lex.WORD.update(words)


def init(name):
    global ds,split,methods,syntax,model,features,mask,schema,jobs,clock,votes,expected
    split = name
    q.setup(split)
    ds,methods,syntax = q.ds,q.methods,q.syntax
    schema = q.source(split)[0]
    model,clock,votes = selector(),q.policy.base.evidence,q.policy.grounding.votes
    data,parents = arrays(split)
    assert int(model.visible.sum())==data['width'] and model.visible[:data['width']].all()
    _,features,mask = tensors(data)
    blob = (STORE/(split+'-base.json')).read_bytes()
    assert q.sha(blob)==q.load(HERE/'base.json')[split]['sha256']
    _,choices = sealed(split)
    expected = [x[1] for x in choices]
    jobs = []
    for (n,stages),(uid,raw) in zip(parents,json.loads(blob),strict=True):
        assert n==uid
        prefix = []
        for t,(text,obs) in enumerate(ds[n]):
            prefix.append((text,syntax[text],obs))
            if t%2:
                continue
            move,serial,opts = stages[t//2]
            bank = []
            for r,values in zip(opts,raw[t//2],strict=True):
                c = methods[tuple(r[0])]
                assert r[3]==c.transactional
                bank.append(SimpleNamespace(contract=c,values=values,local=r[4],earlier=r[1],full=r[2]))
            jobs.append((tuple(prefix),move,serial,bank))
    assert len(jobs)==len(expected)==len(mask)


@torch.inference_mode()
def trial(item):
    label,p = item
    install(p)
    sources = args.Sources(schema)
    grounding = ContractGrounding(schema,votes)
    x = features.clone()
    changes = defaultdict(dict)
    for i,(prefix,move,serial,bank) in enumerate(jobs):
        for j,a in enumerate(bank):
            c = a.contract
            added = sources.fill(prefix,a) if a.local is not None else {}
            vals = a.values | {k:v.value for k,v in added.items()}
            day,_,name = clock.read(prefix,c,vals)
            vals.update({k:v.value for k,v in (day|name).items()})
            if a.local is None:
                vals.update({k:v.value for k,v in grounding.read(prefix,c,vals).items()})
            if vals!=a.earlier:
                changes[i][j+2] = vals
                x[i,j,0] = int(set(c.required)<=vals.keys())
    ids = torch.cat([model.choose(model(x[b],mask[b])) for b in torch.arange(len(x)).split(1024)]).tolist()
    if label=='full':
        assert not changes and ids==expected
    diff = []
    for i,rows in changes.items():
        _,move,serial,bank = jobs[i]
        new,old = ids[i],expected[i]
        if new>=2:
            a = bank[new-2]
            values = rows.get(new,a.earlier)
            if new==old and values==a.earlier:
                continue
            assert set(a.contract.required)<=values.keys()
            diff.append((i,new,a.local if a.local is not None else 1,a.contract.transactional,
                         a.contract.name,values))
        else:
            prior = bool((x[i,:,3].bool() & x[i,:,0].bool()).any())
            if old>=2 or prior!=bool(serial):
                diff.append((i,new,0 if prior else move,False,None,None))
    assert all(i in changes for i,(a,b) in enumerate(zip(ids,expected)) if a!=b)
    blob = json.dumps(diff,sort_keys=True,separators=(',',':')).encode()
    (STORE/(split+'-'+label+'.json')).write_bytes(blob)
    print(split,label,len(changes),len(diff),flush=True)
    return label,dict(sha256=q.sha(blob),menus=len(changes),diff=len(diff))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--learned',action='store_true')
    mode = parser.parse_args().learned
    torch.set_num_threads(1)
    tests = q.load(HERE/'learned.json')['profiles'] if mode else profiles()
    report = dict(protocol=PLAN,table=q.sha(TABLE.read_bytes()),base=q.sha((HERE/'base.json').read_bytes()),
                  profiles=q.sha(json.dumps(tests,sort_keys=True).encode()))
    for group in ('dev','test'):
        init(group)
        with get_context('fork').Pool(min(14,len(tests))) as pool:
            report[group] = dict(pool.map(trial,tests.items(),chunksize=1))
        file = 'learned-frozen.json' if mode else 'frozen.json'
        (HERE/file).write_text(json.dumps(report,indent=2)+'\n')
