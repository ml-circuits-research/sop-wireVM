"""Change one coordinate of the opening context, with the role filled only by the policy."""
from collections import Counter
from datetime import date,timedelta
from multiprocessing import get_context
import json
import torch

from hidden import HERE,STORE,q,selector
from wirevm.reading import Readings
from wirevm.tools.dialogue_space import WORDS
from wirevm.tools.discourse import surface
from wirevm.tools.destinations import terms
from wirevm.tools.entry_evidence import dates,WORD
from wirevm.tools.value_frames import kind,ordinal
from wirevm.tools.joint_transition import transitions

STEP = timedelta(days=7)
HEADER = ('dialogue','turn','read','original','absolute','shifted_relative','shifted_absolute')


def cases():
    origin = q.policy.base.evidence.origin
    offsets = {tuple(WORD[k]):d for k,d in [('before',-1),('reference',0),('next',1),('after',2)]}
    for uid,series in q.ds.items():
        end = next(i for i,(_,o) in enumerate(series) if o)
        prefix = [(s,q.syntax[s],None) for s,_ in series[:end]]
        mentions = [(i,l,h) for i,(t,_,_) in enumerate(prefix) for l,h,v in dates(surface(t),origin)]
        if len(mentions)!=1:
            continue
        i,l,h = mentions[0]
        t,sop,_ = prefix[i]
        tokens = surface(t)[l:h]
        if i%2 or tokens not in offsets or not Counter(tokens)<=Counter(terms(sop)[0]):
            continue
        when = origin+timedelta(days=offsets[tokens])
        method,gold = series[end][1][:2]
        keys = [k for k,v in gold.items() if kind(v)=='day']
        if len(keys)!=1 or gold[keys[0]]!=when.isoformat():
            continue
        spans = list(WORDS.finditer(t))
        rewritten = t[:spans[l].start()]+when.strftime('%B')+' '+ordinal(when.day)+t[spans[h-1].end():]
        yield uid,prefix,i,rewritten,method,gold,gold|{keys[0]:(when+STEP).isoformat()}


@torch.inference_mode()
def run(item):
    uid,prefix,i,text,method,gold,shifted = item
    view = list(prefix)
    sop = readings[text]
    view[i] = (text,sop,None)
    base = q.policy.base.evidence
    clock = base.origin
    def propose(history):
        opts = transitions(q.policy,history)
        return opts.action(model.pick(opts))
    try:
        a = propose(prefix)
        b = propose(view) if sop else None
        base.origin = clock+STEP
        c = propose(prefix)
        d = propose(view) if sop else None
    finally:
        base.origin = clock
    return uid,len(prefix)-1,int(bool(sop)),int(a==(method,gold)),int(b==(method,gold)),int(c==(method,shifted)),int(d==(method,gold))


if __name__=='__main__':
    torch.set_num_threads(1)
    model = selector()
    reader = Readings('rvss')
    for split in ('dev','test'):
        q.setup(split)
        items = list(cases())
        texts = sorted({r[3] for r in items})
        readings = dict(zip(texts,reader.read(texts,jobs=8,chunk=120),strict=True))
        with get_context('fork').Pool(12) as pool:
            rows = pool.map(run,items,chunksize=4)
        (STORE/(split+'-frames.json')).write_text(json.dumps(rows))
        print(split,len(rows),Counter(tuple(r[2:]) for r in rows),flush=True)
