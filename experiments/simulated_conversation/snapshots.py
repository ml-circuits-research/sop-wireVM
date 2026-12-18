"""Lossless foreign keys into committed worlds and append-only tool results."""
from hashlib import sha256

FORMAT = "sop-context-chain-v1"
IDENTITY = ("session", "turn", "step")
SNAPSHOTS = ("public_before", "public_after", "world_before", "world_after")


def signed(row):
    return {**{k:row[k] for k in IDENTITY},
            **{k+"_sha256":sha256(row[k].encode()).hexdigest() for k in SNAPSHOTS}}


def contexts(turns,steps,signatures):
    steps, signatures=iter(steps),iter(signatures)
    step=next(steps,None)
    for turn in turns:
        context=turn["public_context"]
        i=0
        while step and all(step[k]==turn[k] for k in ("session","turn")):
            if int(step["step"])!=i:
                raise ValueError("Step out of order")
            result="\n".join(x for x in (context,step["action"],step["result"]) if x)
            obj={**{k:step[k] for k in IDENTITY},
                 "public_before":context,"public_after":result,"world_before":turn["before"],
                 "world_after":turn["after"] if step["transaction"]=="commit" else turn["before"]}
            if signed(obj)!=next(signatures,None):
                raise ValueError(f"Changed SOP snapshot in {step['session']} at {step['turn']}/{i}")
            yield obj
            context=result
            i+=1
            step=next(steps,None)
    if step or next(signatures,None):
        raise ValueError("Orphaned SOP snapshots")
