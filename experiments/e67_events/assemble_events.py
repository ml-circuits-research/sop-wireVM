"""Add the compact question evidence and checked circuits to the frozen E66 model."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import hashlib,io,json,os,sys
from experiments.e66_reactions.assemble_reactions import build as base

ROOT=Path(__file__).resolve().parent
WORK=Path(os.getenv('E67_WORK','../external-data/wirevm/e67'))


def build(suppress=True,verify=True):
    table=json.loads((ROOT/'table.json').read_text())
    table['suppress']=suppress
    with ZipFile(io.BytesIO(base('e63'))) as z:
        files={k:z.read(k) for k in z.namelist()}
    meta=json.loads(files['manifest.json'])
    kb='worlds/dialogue/event-questions.csv'
    meta['dependencies'][kb]=hashlib.sha256((ROOT.parents[1]/kb).read_bytes()).hexdigest()
    name='event_questions.json'
    files[name]=json.dumps(table,sort_keys=True,separators=(',',':')).encode()
    meta['sha256'][name]=hashlib.sha256(files[name]).hexdigest()
    files['manifest.json']=json.dumps(meta,sort_keys=True).encode()
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for key,value in files.items():
            z.writestr(ZipInfo(key),value,compress_type=ZIP_DEFLATED)
    tag='full' if suppress else 'proposals'
    if verify and hashlib.sha256(buf.getvalue()).hexdigest()!=json.loads((ROOT/'models.json').read_text())[tag]['sha256']:
        raise ValueError('E67 checkpoint mismatch')
    return buf.getvalue()


if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    index={}
    for tag in ('full','proposals'):
        data=build(tag=='full',verify='--init' not in sys.argv)
        path=WORK/f'toolVSS-e67-{tag}.zip'
        if path.exists() and path.read_bytes()!=data:
            raise ValueError('choose a new output path')
        path.write_bytes(data)
        index[tag]=dict(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
    if '--init' in sys.argv:
        (ROOT/'models.json').write_text(json.dumps(index,indent=2)+'\n')
    print(index)
