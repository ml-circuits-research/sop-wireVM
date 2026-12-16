"""Replay just the observed twins. No target values are provided to the interpreter."""
import json
import multiprocessing
from time import monotonic

import torch

from build import HERE, OUT, PLAN, load, write, inputs, source, sha, reading_digest, Readings, SPLITS
from distribution import networks, BASE, PACKAGE
from wirevm.tools.projected_turn import Interpreter

MODES = ('last','speech','full')


def describe(out):
    return dict(move=out.movement,method=out.contract.name if out.contract else None,
                complete=out.complete,values=out.values,
                candidates={k:[a.value for a in cells[1:]] for k,cells in (out.grid or {}).items()})


def project(prefix):
    clean = [(s,readings[s],call) for s,call in prefix]
    speech = [(text,sop,(call[0],{},[]) if call else None) for text,sop,call in clean]
    anchor = next(c[0] for _,_,c in reversed(clean) if c)
    return dict(last=describe(machine.propose(speech[-2:],anchor=anchor)),
                speech=describe(machine.propose(speech)),full=describe(machine.propose(clean)))


def twins(pair):
    return tuple(map(project,pair))


def freeze():
    global readings,machine
    torch.set_num_threads(1)
    meta = load(HERE/'panel.json')
    assert meta['protocol']==PLAN
    reader = Readings('rvss')
    assert reader.cache_key==meta['reader']
    readings = reader.known
    record = dict(protocol=PLAN,models=[sha(f.read_bytes()) for f in (BASE,PACKAGE)],splits={})
    all_texts = set()
    for split,info in meta['splits'].items():
        path = OUT/(split+'-panel.json')
        assert sha(path.read_bytes())==info['sha256']
        schema,ds = source(split)
        pairs = list(inputs(dict(ds),load(path)))
        all_texts.update(s for pair in pairs for prefix in pair for s,_ in prefix)
        machine = Interpreter(schema,BASE,*networks(),year=2019)
        predictions = []
        start = monotonic()
        with multiprocessing.get_context('fork').Pool(12) as pool:
            for i,output in enumerate(pool.imap(twins,pairs,chunksize=12),1):
                predictions.append(output)
                if i%1000==0:
                    print(split,i,round(monotonic()-start,1),flush=True)
        digest = write(OUT/(split+'-predictions.json'),predictions)
        record['splits'][split] = dict(panel=info['sha256'],predictions=digest,pairs=len(predictions))
        print(split,record['splits'][split],flush=True)
    assert reading_digest(all_texts,readings)==meta['readings']
    (HERE/'frozen.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    freeze()
