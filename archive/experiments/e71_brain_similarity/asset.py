"""Publish the reproducible E-only table as modular CSV.gz and reconstruct its packed asset."""
from io import BytesIO
import json
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import numpy as np
from bootstrap import published
from calibrate import sha
from inputs import ROOT,WORK
from paired import CAL
from experiments.e37_planning.export import publish

DOMAIN = 'toolVSS/brain-context-v1'
DIST = WORK/'dist'
FILES = ['vocab.json','vec128.f16.npy']
KEYS = [f'x{i}' for i in range(128)]


def archive():
    for name in FILES:
        assert sha(DIST/name)==CAL['assets'][name]
    path = WORK/'e71-context.zip'
    with ZipFile(path,'w') as z:
        for name in FILES:
            z.writestr(ZipInfo(name),(DIST/name).read_bytes(),compress_type=ZIP_DEFLATED)
    return dict(zip_bytes=path.stat().st_size,zip_sha256=sha(path))


def export():
    words = json.loads((DIST/FILES[0]).read_text())
    matrix = np.load(DIST/FILES[1])
    counts = np.load(DIST/'counts.npy')
    # Short decimal strings round-trip in binary16. CSV file order is vocabulary order.
    rows = [[w,int(n),*v.astype(str)] for w,n,v in zip(words,counts,matrix,strict=True)]
    digest = publish(DOMAIN,['word','count',*KEYS],rows)
    info = json.loads((DIST/'vectors.json').read_text())
    data = dict(domain=DOMAIN,manifest_sha256=digest,rows=len(rows),**archive(),
                construction={k:v for k,v in info.items() if k not in ('seconds','threads','file bytes (float16)')})
    (ROOT/'context.json').write_text(json.dumps(data,indent=2)+'\n')


def restore():
    spec = json.loads((ROOT/'context.json').read_text())
    words = []
    matrix = np.empty((spec['rows'],len(KEYS)),dtype=np.float16)
    for i,row in enumerate(published(DOMAIN,spec['manifest_sha256'])):
        words.append(row['word'])
        matrix[i] = [row[k] for k in KEYS]
    assert len(words)==len(matrix)
    buf = BytesIO()
    np.save(buf,matrix)
    DIST.mkdir(parents=True,exist_ok=True)
    for name,data in zip(FILES,[json.dumps(words,ensure_ascii=False).encode(),buf.getvalue()],strict=True):
        path = DIST/name
        if path.exists():
            assert path.read_bytes()==data
        else:
            path.write_bytes(data)
    print(archive())


if __name__=='__main__':
    if sys.argv[1:]==['export']:
        export()
    restore()
