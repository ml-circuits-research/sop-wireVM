"""Build arm E only on the 120 frozen SODA construction modules."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from wirevm import corpus

ROOT = Path(__file__).resolve().parent
WORK = Path(os.environ['E71'])/'dist'
DIST = Path('../soplang-nlu/strategies/brainvss/dist/vectors.py')


def module(i):
    assert 0 <= i < 120
    name = f'scale-soda-{i:04}'
    texts = [s for _,_,ts in corpus.load(name) for t in ts for s in t['texts']]
    path = WORK/f'{name}.txt'
    data = subprocess.check_output(['node', ROOT/'tokens.mjs'], input=json.dumps(texts).encode())
    assert data.count(b'\n') == len(texts)
    path.write_bytes(data)
    return dict(module=name, sentences=len(texts), sha256=hashlib.sha256(data).hexdigest())


if __name__=='__main__':
    WORK.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(9) as pool, (WORK/'tokens.txt').open('wb') as f:
        manifest = []
        for entry in pool.map(module,range(120)):
            manifest.append(entry)
            src = WORK/(entry['module']+'.txt')
            with src.open('rb') as part:
                shutil.copyfileobj(part,f)
            src.unlink()
            if len(manifest)%10==0:
                print(len(manifest),f.tell(),flush=True)
    (ROOT/'corpus.json').write_text(json.dumps(manifest,indent=2)+'\n')
    subprocess.run([sys.executable,DIST,WORK/'tokens.txt',WORK],check=True)
