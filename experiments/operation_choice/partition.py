"""Train two quote models, neither of which scores its own dialogues."""
import json
import os
from pathlib import Path

import numpy as np

from binder import side
from folds import HERE as REVIEWS
from pack_sources import OUT as TEXT, HERE as TEXT_META, w, source, load, sha
from fit_addresses import train

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ['K'])
PLAN = sha((HERE/'protocol.md').read_bytes())


def assignments():
    schema,ds = source('train')
    methods,queries = w.coordinates(schema)
    with np.load(TEXT/'pack.npz',allow_pickle=False) as pack:
        rows = pack['index']
        np.testing.assert_array_equal(pack['queries'], queries)
    names = []
    for n,turns in ds:
        for i in range(0,len(turns),2):
            call = turns[i+1][1]
            if not call:
                continue
            for qid in methods[call[0]].values():
                assert tuple(rows[len(names),2:]) == (qid,i+1)
                names.append(n)
    assert len(names)==len(rows)
    return [n for n,_ in ds], np.array([side(n) for n in names])


if __name__=='__main__':
    names, groups = assignments()
    info = dict(protocol=PLAN, folds=[])
    for held in (0,1):
        used = [n for n in names if side(n)!=held]
        digest = sha(json.dumps(used).encode())
        for study in ('binders','movement'):
            assert digest == load(REVIEWS/(study+'.json'))['folds'][held]['sha256']
        where = OUT/str(held)
        where.mkdir(exist_ok=True)
        subset = np.flatnonzero(groups!=held)
        print('held',held,'queries',len(subset),flush=True)
        record = train(subset,where)
        info['folds'].append(dict(held=held,queries=len(subset),dialogues=len(used),training=digest,fit=record))
    (HERE/'partitions.json').write_text(json.dumps(info,indent=2)+'\n')
