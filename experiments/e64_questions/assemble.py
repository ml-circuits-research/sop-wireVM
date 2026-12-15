"""Deterministically add E64 count tables to a verified E63 archive."""
import io,json,hashlib,sys
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from experiments.e63_support.assemble import build as base

ROOT=Path(__file__).resolve().parent


def build(verify=True):
    with ZipFile(io.BytesIO(base())) as z:
        files={k:z.read(k) for k in z.namelist()}
    meta=json.loads(files['manifest.json'])
    roles='worlds/dialogue/question-roles.csv'
    meta['dependencies'][roles]=hashlib.sha256((ROOT.parents[1]/roles).read_bytes()).hexdigest()
    files['followups.json']=json.dumps(json.loads((ROOT/'frames.json').read_text()),sort_keys=True,
                                       separators=(',',':')).encode()
    meta['sha256']['followups.json']=hashlib.sha256(files['followups.json']).hexdigest()
    files['manifest.json']=json.dumps(meta,sort_keys=True).encode()
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for name,data in files.items():
            z.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    if verify and hashlib.sha256(buf.getvalue()).hexdigest()!=json.loads((ROOT/'fit.json').read_text())['sha256']:
        raise ValueError('archive SHA-256 mismatch')
    return buf.getvalue()


if __name__=='__main__':
    path=Path(sys.argv[1])
    data=build()
    if path.exists() and path.read_bytes()!=data:
        raise ValueError('Choose another destination')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(),path)
