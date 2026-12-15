"""Sample across the entire construction archive, keeping holdout modules out of training."""
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import numpy as np
from wirevm import corpus
from wirevm.reading import Readings
from wirevm.tools.trajectory import point
from parents import sha

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['LIVEDATA'])
PLAN = sha((HERE/'protocol.md').read_bytes())


def sample(module):
    key = f'scale-soda-{module:04}'
    rows = []
    for uid,_,turns in corpus.load(key):
        h = sha(('active|'+uid).encode())
        i = int(h[32:],16)%len(turns)
        rows.append((h[:32],uid,i,turns[i]['text']))
    return sorted(rows)[:350],sha((corpus.folder(key)/'manifest.csv').read_bytes())


if __name__=='__main__':
    with ProcessPoolExecutor(12) as pool:
        data = list(pool.map(sample,range(120)))
    rows = sorted(row for batch,_ in data for row in batch)
    assert len({uid for _,uid,_,_ in rows})==len(rows)==42000
    print('sampled',len(rows),flush=True)
    reader = Readings('spacy-direct')
    assert reader.cache_key=='spacy-direct-en_core_web_lg'
    sops = reader.read([r[-1] for r in rows],jobs=14,chunk=3400)
    print('interpreted',len(sops),flush=True)
    name = OUT/'background.npy'
    np.save(name,np.stack([point(s) for s in sops]))
    info = dict(protocol=PLAN,reader=reader.cache_key,modules=sha(json.dumps([h for _,h in data]).encode()),
                sample=sha(json.dumps(rows).encode()),readings=sha(json.dumps(sops).encode()),
                n=len(rows),missing=sops.count(None),sha256=sha(name.read_bytes()))
    (HERE/'background.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info,flush=True)
