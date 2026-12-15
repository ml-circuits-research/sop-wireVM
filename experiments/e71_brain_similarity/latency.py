"""Batch-one CPU. Sum paired stage times per text before taking quantiles."""
import json
import os
import platform
from time import perf_counter_ns
import numpy as np
import stars71
from stars71 import Bank, NLU, DIST
from inputs import ROOT, WORK, read, speed_prompts, clinc
from wirevm import parse
from wirevm.tools import intent
from wirevm.tools.brain_similarity import combine,Tracks
from wirevm.toolvss import ToolChat


def stats(samples):
    return dict(n=len(samples),median=float(np.median(samples)),mean=float(np.mean(samples)),
                p95=float(np.percentile(samples,95)))


def timed(f,*args):
    before = perf_counter_ns()
    out = f(*args)
    return out,(perf_counter_ns()-before)/1e6


def extra(arm,encoder,x,kap):
    if arm=='D':
        return encoder.bag(x['words'])
    tree = x['tree']
    if not tree:
        return None
    b = encoder.content(tree)
    if arm=='B':
        return b
    return combine(b,encoder.kinds(tree,kap) if arm=='C' else encoder.neighborhood(tree))


def scan_three(index, point):
    """Same standalone CPU top-three benchmark as E70, outside encoding timing."""
    scores = index @ point
    result = []
    for _ in range(3):
        idx = scores.argmax()
        if scores[idx]<=0:
            break
        result.append(int(idx))
        scores[idx] = -np.inf
    return result


def main():
    prompts = speed_prompts()
    pairs = prompts[:32]+prompts
    read(('speed',[t for t,_ in pairs]))
    records = [json.loads(line) for line in (WORK/'speed.jsonl').open()]
    assert len(records)==1032
    stars71.init()
    bank = Bank('intent')
    policy = ToolChat('models/toolVSS-e60.zip').policy
    shapes = [stars71.kinds(x) if x['tree'] else None for x in records]
    rows = records[32:]
    report = dict(architecture=platform.machine(),cores=sorted(os.sched_getaffinity(0)),
                  reader_ms=stats([x['read'] for x in rows]),cuts_ms=stats([x['cut'] for x in rows]),
                  topology_ms=stats([x['convert'] for x in rows]),missing=sum(not x['tree'] for x in rows),
                  brain_zip=(NLU/'models/release/brainvss.zip').stat().st_size,
                  shared_zip=(NLU/'models/release/shared.zip').stat().st_size,
                  stations=(NLU/'models/stations/webmeet-2026-11-27/model.json').stat().st_size,
                  e60_bytes=sum(v.nbytes for k,v in policy.items() if k.startswith('intent_')))
    inventory = [t for _,t,_,c in clinc('train') if c]
    for arm in 'ABCDE':
        if arm!='A':
            index = np.stack([bank(arm,t) for t in inventory])
            index = index[index.any(axis=1)]
            encoder = Tracks(NLU,json.loads((DIST/'vocab.json').read_text()),np.load(DIST/'vec128.f16.npy'))
        warm, standalone, sizes, scan = [],[],[],[]
        for i,((t,c),x,kap) in enumerate(zip(pairs,records,shapes,strict=True)):
            assert t==x['text']
            if arm=='A':
                clauses = [parse(g) for g in c]
                point, ms = timed(intent.features,clauses)
                full = ms
                _,lookup = timed(intent.neighbors,point,policy,3)
                if i>=32:
                    scan.append(lookup)
            else:
                point,ms = timed(extra,arm,encoder,x,kap)
                if arm=='D':
                    full = ms+x['cut']
                else:
                    ms += x['convert']
                    full = ms+x['read']
                cached = bank(arm,t)
                assert (point is None and not cached.any()) or np.allclose(point,cached,atol=1e-6)
                if point is not None:
                    _,lookup = timed(scan_three,index,point)
                    if i>=32:
                        scan.append(lookup)
            if i>=32:
                warm.append(ms)
                standalone.append(full)
                if point is not None:
                    sizes.append(point.nbytes)
        report[arm] = dict(incremental_ms=stats(warm),standalone_ms=stats(standalone),point_bytes=stats(sizes))
        report[arm]['lookup_ms'] = stats(scan)
        print(arm,report[arm],flush=True)
    (ROOT/'latency.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
