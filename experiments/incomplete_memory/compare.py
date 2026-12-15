"""Replay the same prefix under both trained projections before scoring either population."""
import json
import multiprocessing

import numpy as np
import torch

from prepare_hidden import ORIGINAL, RAW, HERE, OUT, PLAN, sha, load
from build import HERE as PANEL, OUT as PAIRS, write, inputs, reading_digest
from distribution import networks, BASE
from prefixes import SPLITS, source, READER
from run import describe, Interpreter, Readings
from wirevm.tools.revision_model import RevisionModel


def models(schema):
    original,addr = networks()
    cfg = load(HERE/'fit.json')
    checkpoint = OUT/'state.npz'
    assert cfg['protocol']==PLAN and sha(checkpoint.read_bytes())==cfg['sha256']
    alt = RevisionModel(cfg['features'])
    with np.load(checkpoint,allow_pickle=False) as data:
        alt.load_state_dict({k:torch.from_numpy(v) for k,v in data.items()})
    return Interpreter(schema,BASE,original,addr,year=2019),Interpreter(schema,BASE,alt,addr,year=2019)


def replay(prefix):
    full = [(s,syntax[s],call) for s,call in prefix]
    speech = [(s,sop,(c[0],{},[]) if c else None) for s,sop,c in full]
    result = {}
    for name,view in [('speech',speech),('full',full)]:
        base,alt = (describe(model.propose(view)) for model in predictors)
        assert all(base[k]==alt[k] for k in ('move','method','candidates'))
        for policy,r in [('prior',base),('mixed',alt)]:
            del r['candidates']
            r['method'] = list(r['method']) if r['method'] else None
            result[name+'_'+policy] = r
    return result


def snapshot():
    global predictors,syntax
    cfg = load(HERE/'fit.json')
    panel = load(PANEL/'frozen.json')
    reader = Readings('rvss')
    assert reader.cache_key==READER
    syntax = reader.known
    torch.set_num_threads(1)
    audit = dict(protocol=PLAN,weights=cfg['sha256'],splits={})
    seen = set()
    for split in SPLITS[1:]:
        schema,ds = source(split)
        ds = dict(ds)
        predictors = models(schema)
        path = RAW/(split+'.json')
        assert sha(path.read_bytes())==load(ORIGINAL/'frozen.json')['held'][split]['sha256']
        raw = load(path)
        keys = [tuple(p['key']) for p in raw]
        original = [ds[n][:i+1] for n,i in keys]
        path = PAIRS/(split+'-panel.json')
        assert sha(path.read_bytes())==panel['splits'][split]['panel']
        cases = list(inputs(ds,load(path)))
        seen.update(s for sides in cases for u in sides for s,_ in u)
        path = PAIRS/(split+'-predictions.json')
        assert sha(path.read_bytes())==panel['splits'][split]['predictions']
        control = load(path)
        # The movement network is invariant to changes of the final assignment scorer.
        # No nonlocal direction can have a local assignment. Retain the frozen empty
        # proposal for those sides and recompute all local actions, including mistakes.
        local = [(i,j) for i,sides in enumerate(control) for j,r in enumerate(sides) if r['full']['move']>=2]
        work = original + [cases[i][j] for i,j in local]
        with multiprocessing.get_context('fork').Pool(12) as pool:
            answers = []
            for i,res in enumerate(pool.imap(replay,work,chunksize=12),1):
                if i%1000==0:
                    print(split,i,len(work),flush=True)
                answers.append(res)
        paired = [[None,None] for _ in cases]
        for (i,j),output in zip(local,answers[len(keys):],strict=True):
            for mode in ('speech','full'):
                assert all(control[i][j][mode][k]==v for k,v in output[mode+'_prior'].items())
            paired[i][j] = output
        for i,sides in enumerate(paired):
            for j,r in enumerate(sides):
                if r is None:
                    obs = control[i][j]['full']
                    assert obs['move']<2 and not obs['complete'] and obs['move']==control[i][j]['speech']['move']
                    sides[j] = {mode+'_'+fit:obs for mode in ('speech','full') for fit in ('prior','mixed')}
        decisions = list(zip(keys,answers[:len(keys)],strict=True))
        for (_,r),p in zip(decisions,raw,strict=True):
            assert r['full_prior']['values']==p['free']['values']
            assert r['full_prior']['complete']==p['free']['complete']
        digest = write(OUT/(split+'.json'),dict(operations=decisions,pairs=paired))
        audit['splits'][split] = dict(sha256=digest,proposals=len(keys),pairs=len(cases),local_sides=len(local))
        print(split,audit['splits'][split],flush=True)
    assert reading_digest(seen,syntax)==load(PANEL/'panel.json')['readings']
    (HERE/'frozen.json').write_text(json.dumps(audit,indent=2)+'\n')


if __name__=='__main__':
    snapshot()
