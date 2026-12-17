"""Integration check for live teacher inputs in memory, including final batch collation."""
from itertools import islice
import json,zipfile
import numpy as np
import wire_data,gemma_data,bind
from shared import episodes,WORK,fingerprint,CIRCUITS
from types import SimpleNamespace
from wire_fit import Data
from wirevm.tools.runtime import ROOT,_catalog


def verify():
    path=WORK/'dist/catalog.zip' if CIRCUITS else ROOT/'models/editor/references/typed/catalog.zip'
    with zipfile.ZipFile(path) as bundle:
        catalog=json.loads(bundle.read('catalog.json'))
        if CIRCUITS:assert catalog.pop('dataset')==fingerprint()
        assert json.loads(json.dumps(_catalog()))==catalog
    rows=list(islice(episodes(('dev',)),256))
    for ep in rows:
        for i,row in enumerate(ep):
            # Old derived columns must never become features, even at the second turn.
            if i:row['state']='poison'
            row.update(input='poison',trace='poison',svg_sha256='poison')
    rows.extend(islice(episodes(('train',)),128))
    vss=wire_data.prepare(rows)
    vectors=bind.build(vss)
    tokens=gemma_data.prepare(rows)
    assert np.array_equal(vss['dev'],tokens['dev']) and vss['dev'].dtype==np.bool_
    # Exercise the real planner of training batches. A Python list compares
    # to False as one scalar, even when array_equal(list, mask) succeeds.
    data=SimpleNamespace(dev=vss['dev'],lens=vss['lens'])
    assert 0<data.dev.sum()<len(data.dev)
    for valid in (True,False):
        scheduled=np.sort(np.concatenate(Data.order(data,valid,0)))
        assert np.array_equal(scheduled,np.flatnonzero(tokens['dev']==valid))
    assert vectors.shape[0]==len(vss['sizes'])
    assert vss['lens'].sum()==len(vss['wire'])
    assert tokens['offsets'][-1]==len(tokens['tokens'])
    assert (tokens['tokens'][tokens['offsets'][1:]-1]==106).all()
    print({'sessions':len(rows),'turns':len(vss['dev']),'dev':int(data.dev.sum()),'decisions':len(vss['gold']),
           'catalog':'identical','bound':list(vectors.shape),'tokens':len(tokens['tokens'])})


if __name__=='__main__':verify()
