"""Rebuild E66 from either unchanged classifier and a single intervention flag."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import json,hashlib,io,sys,os
import numpy as np
from experiments.e63_support.assemble import build as original
from experiments.e65_choice.assemble_choice import build as joint

ROOT=Path(__file__).resolve().parent
WORK=Path(os.getenv('E66_WORK','../external-data/wirevm/e66'))


def build(parent,verify=True):
    source={'e63':original,'e65':joint}[parent]()
    with ZipFile(io.BytesIO(source)) as z:
        files={k:z.read(k) for k in z.namelist()}
    with np.load(io.BytesIO(files['acts.npz']),allow_pickle=False) as z:
        policy=dict(z)
    payload=io.BytesIO()
    np.savez_compressed(payload,**policy,tone_prefer=np.array([1],dtype=np.int8))
    files['acts.npz']=payload.getvalue()
    meta=json.loads(files['manifest.json'])
    meta['sha256']['acts.npz']=hashlib.sha256(payload.getvalue()).hexdigest()
    files['manifest.json']=json.dumps(meta,sort_keys=True).encode()
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for key,v in files.items():
            z.writestr(ZipInfo(key),v,compress_type=ZIP_DEFLATED)
    if verify and hashlib.sha256(buf.getvalue()).hexdigest()!=json.loads((ROOT/'models.json').read_text())[parent]['sha256']:
        raise ValueError('E66 digest mismatch')
    return buf.getvalue()


if __name__=='__main__':
    index={}
    WORK.mkdir(exist_ok=True,parents=True)
    for parent in ['e63','e65']:
        data=build(parent,verify='--init' not in sys.argv)
        path=WORK/f'toolVSS-e66-{parent}.zip'
        if path.exists() and path.read_bytes()!=data:
            raise ValueError('choose an unused E66_WORK directory')
        path.write_bytes(data)
        index[parent]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
    if '--init' in sys.argv:
        (ROOT/'models.json').write_text(json.dumps(index,indent=2)+'\n')
    print(index)
