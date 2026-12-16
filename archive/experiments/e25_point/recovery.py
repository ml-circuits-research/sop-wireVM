"""Pass true wire points through the same unbinder, with no prediction or response look-up."""
from collections import Counter
import json
from panel import root,soda
from likelihood import load
from wirevm.compose import Compose
from wirevm.decode_vsa import Prefix
from wirevm.sop import parse,REF
import torch

@torch.inference_mode()
def run():
    codec,net=load('point-mix-9492')
    dec=Compose(codec.enc,net,codec.vocab,max_wires=48)
    counts=Counter()
    for _,_,ts in soda()[1024:1536]:
        dec.context(v for _,source,_ in codec.rows(ts[:3]) for v in source)
        for c in ts[3]['circuits']:
            wires=parse(c)
            idx={w.id:j for j,w in enumerate(wires)}
            state=Prefix(codec.enc,48)
            all_right=True
            all_known=True
            for i,(w,p) in enumerate(zip(wires,codec.enc.sentence(c),strict=True)):
                slots=tuple((k,t,idx[v]-i if t==REF else v) for k,t,v in w.slots)
                repeated=len({k for k,_,_ in slots})<len(slots)
                known=all(v in dec.known or v in dec.extra for _,v in w.strings())
                hit=dec.wire(p,state)
                ok=bool(hit and hit[0]==(w.type,slots))
                all_right &= ok
                all_known &= known
                counts.update(wires=1,exact=int(ok),missing=int(not known),known_exact=int(known and ok),
                              repeated_known=int(repeated and known),repeated_exact=int(repeated and ok and known),
                              linked_known=int(bool(w.refs()) and known),linked_exact=int(bool(w.refs()) and ok and known))
                # An error must not affect the next wire in this diagnostic.
                state.append(w.type,slots,state.candidate(w.type,slots))
            counts.update(circuits=1,representable=int(all_known),recovered=int(all_right))
    print(counts)
    (root/'recovery.json').write_text(json.dumps(counts,indent=2)+'\n')
if __name__=='__main__':run()
