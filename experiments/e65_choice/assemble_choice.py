"""Replace only the E63 action weights, dequantization scales and bias."""
import hashlib,io,json,sys
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import numpy as np
from experiments.e63_support.assemble import build as base

ROOT=Path(__file__).resolve().parent


def build(verify=True):
    with ZipFile(io.BytesIO(base())) as z:
        files={k:z.read(k) for k in z.namelist()}
    with np.load(io.BytesIO(files['acts.npz']),allow_pickle=False) as z:
        policy=dict(z)
    with np.load(ROOT/'choice.npz',allow_pickle=False) as z:
        assert set(z.files)=={'weights','scales','bias'}
        for name in z.files:
            assert z[name].shape==policy[name].shape and z[name].dtype==policy[name].dtype
            policy[name]=z[name]
    payload=io.BytesIO()
    np.savez_compressed(payload,**policy)
    files['acts.npz']=payload.getvalue()
    meta=json.loads(files['manifest.json'])
    meta['sha256']['acts.npz']=hashlib.sha256(payload.getvalue()).hexdigest()
    files['manifest.json']=json.dumps(meta,sort_keys=True).encode()
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for key,v in files.items():
            z.writestr(ZipInfo(key),v,compress_type=ZIP_DEFLATED)
    if verify and hashlib.sha256(buf.getvalue()).hexdigest()!=json.loads((ROOT/'fit.json').read_text())['sha256']:
        raise ValueError('checkpoint does not match E65')
    return buf.getvalue()


if __name__=='__main__':
    target=Path(sys.argv[1])
    archive=build()
    if target.exists() and target.read_bytes()!=archive:
        raise ValueError('choose a new output path')
    target.parent.mkdir(exist_ok=True,parents=True)
    target.write_bytes(archive)
    print(hashlib.sha256(archive).hexdigest(),target)
