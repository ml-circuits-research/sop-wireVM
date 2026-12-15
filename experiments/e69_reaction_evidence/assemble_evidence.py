"""Add the learned response evidence to E66 without altering its original parameters."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import json,hashlib,io,sys,os
import numpy as np
from experiments.e66_reactions.assemble_reactions import build as parent

ROOT=Path(__file__).resolve().parent
WORK=Path(os.getenv('E69_WORK','../external-data/wirevm/e69'))


def build(verify=True):
    with ZipFile(io.BytesIO(parent('e63'))) as z:
        files={k:z.read(k) for k in z.namelist()}
    with np.load(io.BytesIO(files['acts.npz']),allow_pickle=False) as z:
        policy=dict(z)
    with np.load(ROOT/'reactions.npz',allow_pickle=False) as z:
        assert all(k.startswith('reaction_') and k not in policy for k in z.files)
        policy.update(z)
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
    if verify and hashlib.sha256(buf.getvalue()).hexdigest()!=json.loads((ROOT/'model.json').read_text())['sha256']:
        raise ValueError('E69 digest mismatch')
    return buf.getvalue()


if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    data=build(verify='--init' not in sys.argv)
    path=WORK/'toolVSS-e69.zip'
    if path.exists() and path.read_bytes()!=data:
        raise ValueError('choose a new directory')
    path.write_bytes(data)
    info=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
    if '--init' in sys.argv:
        (ROOT/'model.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)
