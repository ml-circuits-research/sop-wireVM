"""Compact exact string atoms. No type, slot list, wire, graph or completion is stored."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from . import corpus
from .sop import parse


def literals(sop):
    for wire in parse(sop):
        for _, text in wire.strings():
            yield text


def pack(names, path):
    values = set()
    for name in names:
        for _, split, turns in corpus.load(name):
            if split == 'train' and all(all(t['circuits']) for t in turns) and (len(turns) > 1 or not turns[0]['role']):
                for turn in turns:
                    for sop in turn['circuits']:
                        values.update(literals(sop))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, 'w') as z:
        z.writestr(ZipInfo('values.txt'), '\n'.join(json.dumps(v, ensure_ascii=False) for v in sorted(values)).encode(),
                   compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('NOTICE'), (corpus.ROOT / 'README.md').read_bytes(), compress_type=ZIP_DEFLATED)
    return dict(data=names, strings=len(values), bytes=path.stat().st_size)


def load(path):
    with ZipFile(path) as z:
        return [json.loads(line) for line in z.read('values.txt').splitlines()]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    print(json.dumps(pack(args.data.split(','), args.out), indent=2))
