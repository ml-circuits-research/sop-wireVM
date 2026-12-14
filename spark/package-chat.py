"""Assemble the Python inference files for one chat strategy. No optimizer, CSVs or dense vector table."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ap = argparse.ArgumentParser()
ap.add_argument('--models', type=Path, required=True)
ap.add_argument('--strategy', choices=['wireVSS', 'searchVSS', 'circuitVSS'], required=True)
ap.add_argument('--out', type=Path, required=True)
args = ap.parse_args()
mode = 'wireVSS' if args.strategy == 'searchVSS' else args.strategy
with ZipFile(args.models / (mode + '.zip')) as z:
    config = json.loads(z.read('config.json'))
    if config['mode'] != mode:
        ap.error('wrong predictor')
inventory = 'literals.zip' if config['architecture'] == 'vss-fields-v1' else 'dictionary.zip'
names = [mode + '.zip', 'decodeNL.zip', inventory]
files = [args.models / name for name in names]
if args.out.resolve() in [file.resolve() for file in files]:
    ap.error('choose an output distinct from each component')
checks = []
args.out.parent.mkdir(exist_ok=True, parents=True)
with ZipFile(args.out, 'w') as package:
    for file in files:
        with ZipFile(file) as z:
            if z.testzip() is not None:
                raise ValueError(f'corrupt file in {file}')
        data = file.read_bytes()
        checks.append(hashlib.sha256(data).hexdigest() + '  ' + file.name)
        package.writestr(ZipInfo(file.name), data)
    package.writestr(ZipInfo('SHA256SUMS'), '\n'.join(checks) + '\n')
with ZipFile(args.out) as z:
    for file, check in zip(files, checks):
        if hashlib.sha256(z.read(file.name)).hexdigest() != check.split()[0]:
            raise ValueError(file)
print(json.dumps(dict(mode=mode, dim=config.get('dim', config['width']), width=config['width'],
                      components={file.name: file.stat().st_size for file in files},
                      bytes=args.out.stat().st_size, sha256=hashlib.sha256(args.out.read_bytes()).hexdigest()), indent=2))
