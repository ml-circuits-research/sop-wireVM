"""Versioned, data-only, deterministic checkpoint. No pickle or dynamically loaded code."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import hashlib
import json
from .mining import WIDTH, licensed


def encode(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',',':')).encode()


def save(model, path):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    payload = encode(model)
    meta = dict(strategy='labyrinthVSS', format=1, sha256=hashlib.sha256(payload).hexdigest(),
                counts=model['counts'], training=model.get('training',{}))
    with ZipFile(path,'x') as z:
        for name, data in [('manifest.json', encode(meta)), ('policy.json',payload)]:
            z.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    return meta


def load_model(path):
    with ZipFile(path) as z:
        if sorted(z.namelist()) != ['manifest.json','policy.json']:
            raise ValueError('unexpected bundle members')
        if z.getinfo('manifest.json').file_size > 2**20 or z.getinfo('policy.json').file_size > 2**29:
            raise ValueError('bundle too large for pilot')
        meta = json.loads(z.read('manifest.json'))
        payload = z.read('policy.json')
    if meta['sha256'] != hashlib.sha256(payload).hexdigest():
        raise ValueError('checkpoint checksum mismatch')
    obj = json.loads(payload)
    for d in (meta,obj):
        if d.get('strategy') != 'labyrinthVSS' or d.get('format') != 1:
            raise ValueError('incompatible checkpoint')
    if obj['width'] != WIDTH or obj['counts'] != meta['counts']:
        raise ValueError('inconsistent checkpoint')
    for row in obj['operators']:
        if len(row['vector']) != WIDTH or not licensed(row['parts'], bool(row['slot'])):
            raise ValueError('unlicensed operator or invalid sketch')
    return obj
