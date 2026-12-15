"""Attach checked role counts to the E67 table. No change to the action weights."""
import hashlib,io,json,os,sys
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from wirevm import parse
from wirevm.tools import argument_roles,event_questions
from experiments.e67_events.assemble_events import build as base

ROOT=Path(__file__).resolve().parent
WORK=Path(os.getenv('E68_WORK','../external-data/wirevm/e68'))


def build(verify=True,pooled=False):
    with ZipFile(io.BytesIO(base())) as z:
        files={k:z.read(k) for k in z.namelist()}
    name='event_questions.json'
    table=json.loads(files[name])
    requests=event_questions.C['request'] if pooled else None
    for form in table['forms'].values():
        form.update(argument_roles.mark(parse(form['sop']),requests))
    key='pooled' if pooled else 'roles'
    table[key]=json.loads((ROOT/f'{key}.json').read_text())
    meta=json.loads(files['manifest.json'])
    kb='worlds/dialogue/argument-roles.csv'
    meta['dependencies'][kb]=hashlib.sha256((ROOT.parents[1]/kb).read_bytes()).hexdigest()
    files[name]=json.dumps(table,sort_keys=True,separators=(',',':')).encode()
    meta['sha256'][name]=hashlib.sha256(files[name]).hexdigest()
    files['manifest.json']=json.dumps(meta,sort_keys=True).encode()
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for key,value in files.items():
            z.writestr(ZipInfo(key),value,compress_type=ZIP_DEFLATED)
    record=ROOT/('pooled-model.json' if pooled else 'model.json')
    if verify and hashlib.sha256(buf.getvalue()).hexdigest()!=json.loads(record.read_text())['sha256']:
        raise ValueError('E68 checkpoint mismatch')
    return buf.getvalue()


if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    pooled='--pooled' in sys.argv
    data=build(verify='--init' not in sys.argv,pooled=pooled)
    path=WORK/('toolVSS-e68b.zip' if pooled else 'toolVSS-e68.zip')
    if path.exists() and path.read_bytes()!=data:
        raise ValueError('choose a new output path')
    path.write_bytes(data)
    info=dict(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
    if '--init' in sys.argv:
        (ROOT/('pooled-model.json' if pooled else 'model.json')).write_text(json.dumps(info,indent=2)+'\n')
    print(info)
