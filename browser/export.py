"""Pack a portable, pickle-free wireVSS, pointVSA or circuitVSS with decodeNL distribution for a static worker."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile
import numpy as np
import torch
from wirevm import assistant, distribution


def export(source, destination, decoder=None):
    block=bytearray()
    tensors={}
    def add(name,x):
        block.extend(bytes(-len(block)%4))
        raw=np.ascontiguousarray(x)
        tensors[name]=[len(block),raw.dtype.str,raw.shape]
        block.extend(raw.tobytes())
    def model(path,prefix):
        with zipfile.ZipFile(path) as z:
            state=torch.load(io.BytesIO(z.read('weights.pt')),map_location='cpu',weights_only=True)
            for name,item in state.items():
                if isinstance(item,tuple):
                    values,scale=item
                    add(prefix+name+'.scale',scale.numpy().astype('<f4'))
                else:
                    values=item
                add(prefix+name,values.numpy())
            return json.loads(z.read('config.json'))
    if decoder:
        from wirevm import reading
        cfg=model(source,'')
        nl=model(decoder,'nl.')
        if cfg['architecture']!='circuitVSS-reply':
            raise ValueError('expected a reply model')
        cfg.update(cfg['config'],schema=reading.declared_schema())
        if (cfg['width'],cfg['dim'],cfg['context'])!=(512,8192,128):
            raise ValueError('unsupported reply geometry')
    else:
        with distribution.directory(source) as folder:
            cfg=model(folder/'assistant.zip','')
            nl=model(folder/'decodeNL.zip','nl.')
        if cfg['architecture'] not in ('assistant-v1','pointVSA-v1') or not cfg['pure'] or cfg['width']!=384 or cfg.get('attention') or cfg.get('rebind'):
            raise ValueError('unsupported predictor')
    if cfg['layers'] not in (6,12) or nl['architecture']!='pointer-v1':
        raise ValueError('unsupported architecture')
    words=list(cfg['vocab'])
    symbols=assistant.codes(cfg['schema'],words) if cfg['architecture']=='assistant-v1' else []
    def seeds(labels):
        return np.array([int.from_bytes(hashlib.sha256(label.encode()).digest()[:8],'big') for label in labels],dtype='<u8')
    if symbols:add('symbolSeeds',seeds(json.dumps(k) for k in symbols))
    add('literalSeeds',seeds('literal:'+v for v in words))
    atoms=['role:user','role:assistant','end:turn','end:sentence','inverse']
    for t,desc in cfg['schema']['types'].items():
        atoms.append('type:'+t)
        for k,s in desc['slots'].items():
            s['domain']=json.dumps([sorted(s[f]) for f in ('kinds','options','targets')])
            atoms.extend(['key:'+k,'domain:'+s['domain']])
            atoms.extend('enum:'+x for x in s['options'])
    for i in range(33): atoms.extend(['arity:'+str(i),'slot:'+str(i)])
    atoms.extend('offset:'+str(i) for i in range(-48,49))
    if decoder:
        for label,start,stop in [('turn-wires:',1,129),('turn-parts:',1,25),('boundary:',0,23),('after:',1,129),('pos:',0,128)]:
            atoms.extend(label+str(i) for i in range(start,stop))
    atoms=list(dict.fromkeys(atoms))
    add('atomSeeds',seeds(atoms))
    meta=dict(version=1,source=hashlib.sha256(source.read_bytes()).hexdigest(),nl=nl,
              types=cfg['schema']['types'],words=words,atoms=atoms,symbols=symbols[:-len(words)],tensors=tensors)
    if not symbols:meta['architecture']=cfg['architecture']
    if decoder:meta['decoder']=hashlib.sha256(decoder.read_bytes()).hexdigest()
    if cfg['layers']!=6:meta['layers']=cfg['layers']
    header=json.dumps(meta,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(destination,'w') as z:
        z.writestr(zipfile.ZipInfo('wirevm.bin'),struct.pack('<I',len(header))+header+block,
                   compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    print(json.dumps(dict(bytes=destination.stat().st_size,sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                          source=meta['source'],literals=len(words),format=1),indent=2))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path)
    ap.add_argument('destination',type=Path)
    ap.add_argument('--decoder',type=Path,help='decodeNL.zip for circuitVSS archives')
    args=ap.parse_args()
    export(args.source,args.destination,args.decoder)
