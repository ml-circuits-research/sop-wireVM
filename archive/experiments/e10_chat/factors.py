"""Score unconstrained next decisions under correct history on the same turns as recall.py."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import torch
from torch.nn import functional as F
from wirevm import assistant as a
from recall import panel


@torch.inference_mode()
def score(codec, net, items):
    examples = []
    for past, answer in items:
        # Feed earlier assistant turns without scoring them.
        history = len(list(codec.rows(past)))
        for x, labels in codec.chunks(past+[answer], score_from=history):
            examples.append((x,labels))
    counts = defaultdict(lambda: [0,0])
    def record(key, correct):
        counts[key][0] += int(correct)
        counts[key][1] += 1
    for i in range(0,len(examples),8):
        x, rows, columns, actions, sources = a.pack_batch(examples[i:i+8])
        h = net.encode(x.float())
        initial = net.state(h[rows, columns]).unsqueeze(0)
        inputs = F.pad(actions[:, :-1].clamp(min=0), (1, 0))
        outputs, _ = net.fields(codec.book[inputs], initial)
        valid = actions>=0
        best = torch.full_like(actions,-1)
        best[valid] = torch.cat([net.scores(chunk,codec.book).argmax(-1)
                                 for chunk in outputs[valid].split(512)])
        matched = (best == actions) & (actions!=codec.ids[a.UNKNOWN])
        which, field = (sources>=0).nonzero(as_tuple=True)
        if len(which):
            keys = net.source(h)[rows[which]]
            query = net.copy(outputs[which,field])
            logits = (keys * query[:,None]).sum(-1)
            future = torch.arange(h.shape[1],device=h.device)[None] > columns[which,None]
            ptr = logits.masked_fill(future,-torch.inf).argmax(-1)
            matched[which,field] &= ptr == sources[which,field]
        for ids, hits in zip(actions.tolist(),matched.tolist()):
            n = sum(k>=0 for k in ids)
            arity = (n-2)//2
            bucket = '0-2' if arity<=2 else '3-5' if arity<=5 else '6+'
            if n>1:
                record('wire',all(hits[:n]))
                record('wire_'+bucket,all(hits[:n]))
            for k,correct in zip(ids[:n],hits):
                name = codec.symbols[k][0]
                record(name,correct)
                if name in (a.STR,'copy','unknown'):
                    record('literal_or_unknown',correct)
                    record('literal_or_unknown_'+bucket,correct)
    return dict(sorted(counts.items()))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--data',required=True)
    ap.add_argument('--models',type=Path,required=True)
    ap.add_argument('--n',type=int,default=64)
    args=ap.parse_args()
    codec,net,epoch=a.load(args.models)
    domains={name:{s:score(codec,net,items) for s,_,items in panel(name,args.n,full=True)}
             for name in args.data.split(',')}
    print(json.dumps(dict(epoch=epoch,seed=731,n=args.n,fields=['correct','total'],domains=domains),indent=2))
