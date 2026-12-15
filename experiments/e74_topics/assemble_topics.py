"""Combine only the deltas. Validate the compact distribution and its parent."""
import io,sys,json
import numpy as np
from train_ground import pack,ToolChat,DELTA,restore,digest
from event_data import STORE,HERE


def build():
    restore()
    assert digest((HERE/'reaction.npz').read_bytes())==json.loads((HERE/'fit.json').read_text())['sha']
    with np.load(DELTA,allow_pickle=False) as old,np.load(HERE/'reaction.npz',allow_pickle=False) as new:
        b = pack({**old,**new},'E74')
    receipt = dict(sha=digest(b),bytes=len(b))
    dest = HERE/'archive.json'
    if dest.exists():
        assert receipt==json.loads(dest.read_text())
    else:
        dest.write_text(json.dumps(receipt,indent=2)+'\n')
    STORE.mkdir(exist_ok=True,parents=True)
    (STORE/'toolVSS-e74.zip').write_bytes(b)
    return b


def agents():
    return [ToolChat(io.BytesIO(b)) for b in (restore(),build())]


if __name__=='__main__':
    print(len(build()))
