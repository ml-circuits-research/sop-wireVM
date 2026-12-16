"""Apply only the small count-table delta to the released E60 ZIP."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import hashlib,io,json,sys
import numpy as np

ROOT=Path(__file__).resolve().parent


def build(*,supplement=None):
    source=ROOT if supplement is None else supplement.parent
    expected=json.loads((source/'fit.json').read_text())['sha256']
    with ZipFile(ROOT.parents[1]/'models/toolVSS-e60.zip') as z:
        files={key:z.read(key) for key in z.namelist()}
    with np.load(io.BytesIO(files['acts.npz']),allow_pickle=False) as old:
        policy=dict(old)
    with np.load(ROOT/'context.npz',allow_pickle=False) as new:
        policy.update(new)
    if supplement is not None:
        with np.load(supplement,allow_pickle=False) as additional:
            policy.update(additional)
    contents=io.BytesIO()
    np.savez_compressed(contents,**policy)
    files['acts.npz']=contents.getvalue()
    meta=json.loads(files['manifest.json'])
    meta['sha256']['acts.npz']=hashlib.sha256(files['acts.npz']).hexdigest()
    files['manifest.json']=json.dumps(meta,sort_keys=True).encode()
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for name,data in files.items():
            z.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    if hashlib.sha256(buf.getvalue()).hexdigest()!=expected:
        raise ValueError('Archive SHA-256 mismatch')
    return buf.getvalue()


if __name__=='__main__':
    path=Path(sys.argv[1])
    data=build()
    if path.exists() and path.read_bytes()!=data:
        raise ValueError('Choose a different path to avoid overwriting an existing file')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(),path)
