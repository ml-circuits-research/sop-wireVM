"""Preserve all usable actions rather than treating only a demonstrated move as correct."""
from collections import Counter
from multiprocessing import get_context
from time import perf_counter
import json
import csv
from urllib.parse import urlencode
import numpy as np

from episodes import WORK, HERE, record
from outcome import target
import context
from wirevm.tools.intervention import Act
from wirevm.tools.verified_actions import actions, with_contracts


def example(task):
    e,uid = task
    if e is None:
        turns = [((),context.noise[uid],{})]
    else:
        turns = e.turns
    messages,own,visible = [],[],{}
    state=[]
    for i,(asked,text,shown) in enumerate(turns):
        if i:
            own.append(Act.ask(e.name[0],asked))
        messages.append((text,context.syntax[text]))
        visible.update(shown)
        choices,x = actions(context.actor(uid),context.b.linked,messages,own)
        if not choices:
            continue
        outcomes = [target(tables,e,visible,c) for c in choices]
        extra=with_contracts(context.actor(uid).parent.base.policy.catalog,messages,choices,x)
        state.append((i,x,outcomes,choices,extra[:,x.shape[1]:]))
    return uid,state


def freeze():
    global tables
    schema,tables,episodes,rejected = record('train')
    context.init('train',schema)
    jobs=[(e,e.uid) for e in episodes]+[(None,k) for k in context.noise]
    start=perf_counter()
    x, labels, lengths, keys = [],[],[],[]
    audit,signals=[],[]
    with get_context('fork').Pool(12) as pool:
        for j,(uid,states) in enumerate(pool.imap(example,jobs,chunksize=8)):
            for step,features,results,choices,extra in states:
                signals.append(extra)
                audit.extend((uid,step,j,*c.method,c.field,urlencode(c.args),outcome)
                             for j,(c,outcome) in enumerate(zip(choices,results,strict=True)))
                keys.append((uid,step))
                x.append(features)
                lengths.append(len(results))
                labels.extend(results)
            if j%2000==0:
                print(j,len(x),len(labels),round(perf_counter()-start,1),flush=True)
    samples=np.concatenate(x)
    assert np.isfinite(samples).all()
    positive=np.asarray([s in ('result','gain') for s in labels],np.float32)
    np.savez(WORK/'examples.npz',x=samples,y=positive,lengths=lengths)
    info=dict(dialogues=len(episodes),noise=len(context.noise),steps=sum(len(e.turns) for e in episodes),
              menus=len(keys),shape=samples.shape,labels=dict(Counter(labels)),
              keys=context.b.q.sha(json.dumps(keys).encode()),
              digest=context.b.q.sha((WORK/'examples.npz').read_bytes()))
    with (WORK/'action-labels.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('dialogue','step','index','service','method','question','arguments','outcome'))
        w.writerows(audit)
    np.save(WORK/'signals.npy',np.concatenate(signals),allow_pickle=False)
    print(info,flush=True)
    (HERE/'training.json').write_text(json.dumps(info,indent=2)+'\n')


if __name__=='__main__':
    freeze()
