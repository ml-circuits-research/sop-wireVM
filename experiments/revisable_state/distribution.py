"""Research distribution of the two new networks. Reference the shared selector by digest."""
import argparse
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import numpy as np
import torch

from evidence import HERE, OUT, PLAN, sha, load
from partition import TEXT, TEXT_META
from wirevm.tools.revision_model import RevisionModel
from wirevm.tools.address_model import AddressModel

ROOT = HERE.parents[1]/'models/toolVSS'
BASE = ROOT/'trajectory-transfer.zip'
PACKAGE = ROOT/'revisable-state.zip'


def manifest():
    base = load(HERE.parent/'trajectory/transfer-online.json')
    state = load(HERE/'fit.json')
    pointer = load(TEXT_META/'fit.json')
    assert base['sha256']==sha(BASE.read_bytes())
    assert state['protocol']==PLAN
    return dict(protocol=PLAN,features=state['features'],base=BASE.name,base_sha256=base['sha256'],
                arrays={'state.npz':state['sha256'],'addresses.npz':pointer['sha256']},
                attribution='https://github.com/ml-circuits-research/sop-llm-dataset/blob/3f7cc3dc/dataset/toolVSS/DISCOURSE.md')


def package():
    meta = manifest()
    blobs = {p.name:p.read_bytes() for p in (OUT/'state.npz',TEXT/'addresses.npz')}
    assert {k:sha(raw) for k,raw in blobs.items()}==meta['arrays']
    buf = io.BytesIO()
    with ZipFile(buf,'w',compression=ZIP_STORED) as z:
        z.writestr(ZipInfo('manifest.json'),json.dumps(meta,sort_keys=True))
        for name,raw in blobs.items():
            z.writestr(ZipInfo(name),raw)
    PACKAGE.write_bytes(buf.getvalue())
    info = dict(sha256=sha(buf.getvalue()),bytes=len(buf.getvalue()),**meta)
    (HERE/'distribution.json').write_text(json.dumps(info,indent=2)+'\n')


def networks():
    report = load(HERE/'distribution.json')
    assert sha(PACKAGE.read_bytes())==report['sha256']
    with ZipFile(PACKAGE) as z:
        meta = json.loads(z.read('manifest.json'))
        assert meta==manifest()
        state, address = RevisionModel(meta['features']), AddressModel()
        for net,k in ((state,'state.npz'),(address,'addresses.npz')):
            raw = z.read(k)
            assert sha(raw)==meta['arrays'][k]
            with np.load(io.BytesIO(raw),allow_pickle=False) as a:
                net.load_state_dict({name:torch.from_numpy(v) for name,v in a.items()})
    return state.eval(), address.eval()


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--verify',action='store_true')
    if not cli.parse_args().verify:
        package()
    nets = networks()
    print(PACKAGE.name,PACKAGE.stat().st_size,[sum(p.numel() for p in net.parameters()) for net in nets])
