"""Bind candidates to observations before opening the evaluation targets."""
from multiprocessing import get_context
import json
import os
from time import monotonic
import torch

from panel import HERE,OUT,PLAN,POPULATIONS,load,sha,corpus,Readings,READER
from distribution import BASE,networks
from prefixes import timeline,read
from wirevm.tools.open_catalog import Catalog
from wirevm.tools.projected_turn import Interpreter


def bind(job):
    n,i,options = job
    prefix = [(s,syntax[s],call) for s,call in dialogues[n][:i+1]]
    results = {}
    for j in options:
        p = machine.bind(prefix,methods[j],move=j)
        results[str(j)] = dict(values=p.values,complete=p.complete,
                               available={k:[a.value for a in cells if a.value is not None]
                                          for k,cells in p.grid.items()})
    return results


def freeze(split):
    global dialogues,machine,methods,syntax
    begin = monotonic()
    schema,ds = corpus(split)
    lib = Catalog(schema)
    methods = lib.methods
    meta = load(HERE/('social.json' if split=='soda' else split+'.json'))
    if split=='soda':
        reader = Readings('rvss')
        assert reader.cache_key==READER
        texts = [turns[0][0] for _,turns in ds]
        syntax = {s:reader.known[s] for s in texts}
        assert sha(json.dumps([syntax[s] for s in texts]).encode())==meta['readings']['readings']
    else:
        syntax,info = read(ds)
        assert info==meta['readings']
    dialogues = dict(ds)
    machine = Interpreter(schema,BASE,*networks(),year=2019)
    file = OUT/(split+'-moves.json')
    assert sha(file.read_bytes())==load(HERE/'moves.json')[split]
    moves = load(file)
    steps = [(n,i,anchor is None) for n,turns in ds for i,_,_,anchor in timeline(turns)]
    assert sha(json.dumps([(n,i) for n,i,_ in steps]).encode())==meta['keys']
    jobs = []
    for (n,i,early),arms in zip(steps,moves,strict=True):
        options = sorted({j for j,now in arms if j>=0 and (early or now)})
        if options:
            jobs.append((n,i,options))
    print(split,len(jobs),'prefixes',sum(len(o) for _,_,o in jobs),'bindings',flush=True)
    path = OUT/(split+'-ground.json')
    with get_context('fork').Pool(int(os.environ.get('JOBS','12'))) as pool:
        values = []
        for ix,result in enumerate(pool.imap(bind,jobs,chunksize=12)):
            n,i,_ = jobs[ix]
            values.append((n,i,result))
            if (ix+1)%5000==0:
                print(split,ix+1,round(monotonic()-begin,1),flush=True)
    path.write_text(json.dumps(values,separators=(',',':')))
    print(split,'frozen',round(monotonic()-begin,1),flush=True)
    return dict(sha256=sha(path.read_bytes()),prefixes=len(jobs),bindings=sum(len(o) for _,_,o in jobs))


if __name__=='__main__':
    torch.set_num_threads(1)
    records = {s:freeze(s) for s in POPULATIONS}
    meta = dict(protocol=PLAN,models={k:v['sha256'] for k,v in load(HERE/'fit.json')['fits'].items()},
                moves=load(HERE/'moves.json'),ground=records,
                binder=load(HERE.parent/'revisable_state/distribution.json')['sha256'])
    (HERE/'frozen.json').write_text(json.dumps(meta,indent=2)+'\n')
