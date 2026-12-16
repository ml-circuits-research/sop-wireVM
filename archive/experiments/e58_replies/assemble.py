"""Reconstruct the exact E58 archive from the E56 ZIP and the E57 count table."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SHA256 = '61e8004b521babd2d9a063492fb267cdbd3d25d025370f8444ede59e6094c9d9'


def assemble():
    with ZipFile(ROOT / 'models/toolVSS-e56.zip') as base:
        files = {key: base.read(key) for key in base.namelist()}
    with np.load(io.BytesIO(files['acts.npz']), allow_pickle=False) as router:
        policy = dict(router)
    with np.load(ROOT / 'experiments/e57_affect/affect.npz', allow_pickle=False) as counts:
        policy.update(counts)
    buf = io.BytesIO()
    np.savez_compressed(buf, **policy, guarded=[1])
    files['acts.npz'] = buf.getvalue()
    manifest = json.loads(files['manifest.json'])
    manifest['sha256']['acts.npz'] = hashlib.sha256(files['acts.npz']).hexdigest()
    files['manifest.json'] = json.dumps(manifest, sort_keys=True).encode()
    buf = io.BytesIO()
    with ZipFile(buf, 'w') as out:
        for name, data in files.items():
            out.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    archive = buf.getvalue()
    if hashlib.sha256(archive).hexdigest() != SHA256:
        raise ValueError('E58 distribution checksum mismatch')
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    target = parser.parse_args().output
    data = assemble()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.read_bytes() != data:
        parser.error('Choose a new path to avoid overwriting a different file')
    target.write_bytes(data)
    print(SHA256, target)
