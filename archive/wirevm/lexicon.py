"""Compact shared decoder dictionary. Rebuild vectors at the dimension of the loaded predictor."""
import argparse
import csv
import io
import json
from pathlib import Path
import zipfile

from . import corpus


def training(name):
    seen = set()
    for _, split, turns in corpus.load(name):
        if split == 'train' and all(all(t['circuits']) for t in turns):
            for t in turns:
                for sop in t['circuits']:
                    if sop not in seen:
                        seen.add(sop)
                        yield sop


def pack(name, path):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    manifest = (corpus.folder(name) / 'manifest.csv').read_bytes()
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr(zipfile.ZipInfo('source.csv'), manifest, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('NOTICE'), (corpus.ROOT / 'README.md').read_bytes(),
                   compress_type=zipfile.ZIP_DEFLATED)
        info = zipfile.ZipInfo('circuits.sop')
        info.compress_type = zipfile.ZIP_DEFLATED
        with z.open(info, 'w') as out:
            count = 0
            for sop in training(name):
                out.write(sop.replace('\n', ' ').encode('utf8') + b'\n')
                count += 1
    return dict(domain=name, circuits=count, bytes=path.stat().st_size)


def unpack(path, release=None):
    with zipfile.ZipFile(path) as z:
        meta = next(csv.DictReader(io.StringIO(z.read('source.csv').decode('utf8'))))
        if release is not None and release != meta['release']:
            raise ValueError('dictionary and reader releases do not match')
        with z.open('circuits.sop') as f:
            for line in f:
                yield corpus.multiline(line.decode('utf8').rstrip('\n'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    print(json.dumps(pack(args.data, args.out), indent=2))
