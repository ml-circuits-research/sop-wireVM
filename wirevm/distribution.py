"""Bundle a trained chat stack. The SOP reader remains a separate dependency."""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

CORE = {'assistant.zip', 'decodeNL.zip', 'semantics.npz'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build(folder, path):
    with zipfile.ZipFile(folder/'assistant.zip') as src:
        cfg = json.loads(src.read('config.json'))
    if cfg['architecture'] not in ('assistant-v1', 'pointVSA-v1'):
        raise ValueError('unsupported predictor')
    names = CORE | ({'utterance.zip'} if cfg.get('meaning') else set())
    if cfg.get('pure'):
        names = names - {'semantics.npz'}
    if (folder/'anchors.npz').is_file():
        if not cfg.get('meaning'):
            raise ValueError('input summaries require a semantic encoder')
        names.add('anchors.npz')
    parts = {name: (folder/name).read_bytes() for name in sorted(names)}
    manifest = dict(format=1, epoch=cfg['epoch'], reader='soplang-nlu (external)',
                    sha256={k:digest(v) for k,v in parts.items()})
    parts['manifest.json'] = json.dumps(manifest,sort_keys=True,indent=2).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path,'w') as dest:
        for name, data in parts.items():
            dest.writestr(zipfile.ZipInfo(name), data)
    return dict(manifest, bytes=path.stat().st_size, bundle_sha256=digest(path.read_bytes()))


@contextmanager
def directory(path):
    path = Path(path)
    if path.is_dir():
        yield path
        return
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as src:
        meta = json.loads(src.read('manifest.json'))
        files = set(meta['sha256'])
        if meta['format'] != 1 or files not in (CORE - {'semantics.npz'}, CORE, CORE | {'utterance.zip'}, CORE | {'utterance.zip','anchors.npz'}):
            raise ValueError('unsupported chat bundle')
        for name in files:
            data = src.read(name)
            if digest(data) != meta['sha256'][name]:
                raise ValueError('checksum mismatch for ' + name)
            (Path(tmp)/name).write_bytes(data)
        yield Path(tmp)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('models', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.models,args.out),indent=2))
