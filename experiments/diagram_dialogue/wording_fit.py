"""Exactly two fits using the same execution-based search and the same learning algorithm."""
from collections import Counter
from multiprocessing import get_context
from time import monotonic
import json,pickle,sys

import discover
from wording_data import additional,DEST
from scenarios import frozen,HERE
from wirevm.tools.drawing import ROOT,menu
from wirevm.tools.drawing_policy import context
from wirevm.tools.terminal_choice import fit

BASE=DEST/'roles.zip'
EXPANDED=ROOT/'models/toolVSS/drawing-wording.zip'


def source(part):
    if part=='original':
        return frozen('train')
    return additional()


def collect(part):
    tasks,discover.INPUTS=source(part)
    stats=Counter()
    rejected=Counter()
    with get_context('fork').Pool(8) as pool,(DEST/(part+'.bin')).open('wb') as out:
        for t,(uid,(path,reason)) in zip(tasks,pool.imap(discover.job,tasks,chunksize=8),strict=True):
            assert t.uid==uid
            pickle.dump((uid,path,reason),out,protocol=5)
            if reason is not None:
                rejected[str(reason)]+=1
            else:
                stats['solved']+=1
                stats['states']+=len(path)
                stats['edits_and_stops']+=len(t.turns)
                stats['winning_options']+=sum(len(v) for f,v in path)
    report=dict(total=len(tasks),rejected=rejected,**stats)
    print(part,report,flush=True)
    (DEST/(part+'-coverage.json')).write_text(json.dumps(report))


def paths(part):
    tasks,_=source(part)
    with (DEST/(part+'.bin')).open('rb') as fh:
        for t in tasks:
            uid,path,reason=pickle.load(fh)
            assert t.uid==uid
            yield t,path,reason


def samples(parts):
    for part in parts:
        for t,path,reason in paths(part):
            for state,winners in path:
                options=menu(state)
                positive={i for i,c in enumerate(options) if c.key in winners}
                assert len(positive)==len(winners)
                yield context(state,options),positive


def train(part):
    for path,parts in [(BASE,['original']),(EXPANDED,['original','varied'])]:
        if part!=parts[-1]:
            continue
        start=monotonic()
        model=fit(samples(parts))
        model.save(path,{k:(ROOT/k).read_bytes() for k in ['worlds/drawing/catalog.csv','schemas/tools/drawing.sop']})
        print(path,path.stat().st_size,round(monotonic()-start,2),'s',flush=True)


if __name__=='__main__':
    if sys.argv[1:] in (['original'],['varied']):
        collect(sys.argv[1])
    elif sys.argv[1:] in (['train','original'],['train','varied']):
        train(sys.argv[2])
    else:
        raise SystemExit('expected [train] original or [train] varied')
