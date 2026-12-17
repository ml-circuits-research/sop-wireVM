"""Install one verified edition for the reference-capable editor in both JS runtimes."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from shared import SPEC, WORK, WORLD, fingerprint


def install():
    if not WORLD:
        raise ValueError('Use conversation_run.py world world/install')
    model=Path('models/editor/references')
    dataset=fingerprint()
    reports=SPEC.parent/'comparison'
    for mode in ('toolVSS','wireVSS','toolLLM'):
        report=json.loads((reports/(mode+'-total.json')).read_text())
        if report['manifest']!=dataset or report['model']!=mode:
            raise ValueError('Mismatched test '+mode)
    for panel in ('checks','people-checks'):
        checks=json.loads((SPEC.parent/(panel+'.json')).read_text())
        if not checks['command'].startswith('conversation_run.py world ') or any(
                checks['checks'][k]['mismatch'] or not checks['checks'][k]['matched']
                for k in ('toolVSS','wireVSS','replay')):
            raise ValueError('Failed parity '+panel)

    def verified(src,entry):
        name=entry['name']
        if Path(name).name!=name:
            raise ValueError(name)
        body=(src/name).read_bytes()
        if len(body)!=entry['bytes'] or sha256(body).hexdigest()!=entry['sha256']:
            raise ValueError('Mismatched part '+name)
        return src/name

    with TemporaryDirectory(dir=model.parent) as storage:
        temp=Path(storage)
        for subdir,dest in [('dist',temp),('typed',temp/'typed')]:
            src=WORK/subdir
            dest.mkdir(exist_ok=True)
            release=json.loads((src/'release.json').read_text())
            if release['dataset']!=dataset:
                raise ValueError(subdir)
            for name in ('catalog','wireVSS','toolVSS'):
                file=verified(src,release['archives'][name])
                if file.name!=name+'.zip':
                    raise ValueError(name)
                copyfile(file,dest/file.name)
                with ZipFile(file) as z:
                    meta=json.loads(z.read('catalog.json' if name=='catalog' else 'manifest.json'))
                    if meta['dataset']!=dataset:
                        raise ValueError('Mismatched catalog or weights')
            copyfile(src/'release.json',dest/'release.json')
        for name in ('toolVSS.zip','wireVSS.zip'):
            if (temp/name).read_bytes()!=(temp/'typed'/name).read_bytes():
                raise ValueError('Mismatched weights '+name)

        src=WORK/'distribution/assistant-Q5_0'
        meta=json.loads((src/'model.json').read_text())
        if meta['dataset']!=dataset or not meta['parts']:
            raise ValueError('Mismatched language policy')
        dest=temp/'toolLLM'
        dest.mkdir()
        h=sha256()
        count=0
        for i,item in enumerate(meta['parts'],1):
            file=verified(src,item)
            if file.name!=f'toolLLM-{i:02}.zip':
                raise ValueError('Unexpected part order')
            with ZipFile(file) as z:
                for name in ('Notice.txt','Terms.txt','Prohibited-Use.txt'):
                    body=z.read(name)
                    if i==1:(dest/name).write_bytes(body)
                    if (dest/name).read_bytes()!=body:
                        raise ValueError('Inconsistent license')
                chunk=z.read('modified.gguf.part')
                h.update(chunk)
                count+=len(chunk)
            copyfile(file,dest/file.name)
        if h.hexdigest()!=meta['sha256'] or count!=meta['bytes']:
            raise ValueError('GGUF checksum')
        copyfile(src/'model.json',dest/'model.json')
        files={p.relative_to(temp) for p in temp.rglob('*') if p.is_file()}
        if files!={p.relative_to(model) for p in model.rglob('*') if p.is_file()}:
            raise ValueError('Review the changed release file list before installing')
        for name in sorted(files):
            (temp/name).replace(model/name)
        print('Installed',len(files),'files',dataset)


if __name__=='__main__':
    install()
