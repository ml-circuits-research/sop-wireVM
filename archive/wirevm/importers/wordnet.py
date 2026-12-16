"""Build a small versioned noun graph from the WordNet zip used by sop-knowledge-worlds."""
import argparse
import csv
import hashlib
import io
from collections import Counter
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

SHA = '2a9e7da7d0c17ad875e4171a4d28ae17ab6969c7d67f1cf0f59d65c66d0fdd37'
SOURCE = Path('../sop-knowledge-worlds/sources/wordnet/raw/wordnet31.zip')
ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / 'worlds/dialogue/wordnet31-nouns.zip'
LINKS = {'@': 'isA', '@i': 'instanceOf', '#p': 'partOf', '#m': 'memberOf', '#s': 'substanceOf'}


def noun_rows(data):
    for line in data.decode('utf-8').splitlines():
        if not line or not line[0].isdigit():
            continue
        fields = line.partition('|')[0].split()
        end = 4 + 2 * int(fields[3], 16)
        labels = [label.replace('_', ' ') for label in fields[4:end:2]]
        refs = {k: [] for k in LINKS}
        for pos in range(end + 1, end + 1 + 4 * int(fields[end]), 4):
            kind, target, part, scope = fields[pos:pos+4]
            if kind in refs and part == 'n' and scope == '0000':
                refs[kind].append(target)
        if any('|' in label for label in labels):
            raise ValueError('unexpected alias separator')
        yield [fields[0], '|'.join(labels), *(' '.join(ids) for ids in refs.values())]


def build(source, dest):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('expected the pinned WordNet 3.1 archive')
    with ZipFile(io.BytesIO(raw)) as src:
        data = src.read('wordnet31/data.noun')
        notice = src.read('wordnet31/LICENSE')
    rows = list(noun_rows(data))
    ids = {r[0] for r in rows}
    if len(ids) != len(rows) or any(t not in ids for r in rows for v in r[2:] for t in v.split()):
        raise ValueError('bad WordNet references')
    counts = Counter()
    for row in rows:
        for key, v in zip(LINKS.values(), row[2:]):
            counts[key] += len(v.split())
    with ZipFile(dest, 'w') as z:
        def put(name, payload):
            z.writestr(ZipInfo(name), payload, compress_type=ZIP_DEFLATED, compresslevel=9)
        put('LICENSE', notice)
        put('SOURCE.txt', f'Princeton WordNet 3.1, data.noun\nSource zip SHA-256 {SHA}\n'
            'WordNet 3.1 Copyright 2011 by Princeton University. All rights reserved.\n'
            + b'\n'.join(data.splitlines()[:29]).decode() + '\n')
        for i in range(0, len(rows), 999):
            out = io.StringIO()
            writer = csv.writer(out, lineterminator='\n')
            writer.writerow(['offset', 'labels', *LINKS.values()])
            writer.writerows(rows[i:i+999])
            put(f'nouns/{i//999:03}.csv', out.getvalue())
    return dict(synsets=len(ids), **counts, bytes=dest.stat().st_size,
                sha256=hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=SOURCE)
    ap.add_argument('--output', type=Path, default=PACK)
    args = ap.parse_args()
    print(build(args.source, args.output))
