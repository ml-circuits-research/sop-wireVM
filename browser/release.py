"""Build the three primary portable models at one shared, completed pass."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import os
from export import export

base=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))
models={'wireVSS':'wire12','pointVSA':'point12','circuitVSS':'circuit6'}


def build(epoch,folder):
    receipt=json.loads((base/'e29/blend/progress.json').read_text())[epoch-1]
    assert receipt['epoch']==epoch
    receipt_file=Path('experiments/e31_breadth/final/verified.json')
    info=json.loads(receipt_file.read_text())
    for key in ('items','targets'):
        assert receipt[key]==info[key]
    archive=base/'models/e29'
    nl=archive/models['wireVSS']/str(epoch)/'decodeNL.zip'
    files={}
    for mode,key in models.items():
        circuit=mode=='circuitVSS'
        source=archive/key/str(epoch)/('circuit.zip' if circuit else 'chat.zip')
        dest=folder/(mode+'.zip')
        export(source,dest,nl if circuit else None)
        files[mode]=dict(name=dest.name,model=key,source=sha256(source.read_bytes()).hexdigest(),
                         bytes=dest.stat().st_size,sha256=sha256(dest.read_bytes()).hexdigest())
    manifest=dict(label=f'E29 · pass {epoch}',epoch=epoch,dataset=info,models=files,
                  decoder=sha256(nl.read_bytes()).hexdigest(),order=receipt['order'])
    (folder/'release.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('epoch',type=int,choices=(1,4,8))
    parser.add_argument('folder',type=Path)
    opts=parser.parse_args()
    build(opts.epoch,opts.folder)
