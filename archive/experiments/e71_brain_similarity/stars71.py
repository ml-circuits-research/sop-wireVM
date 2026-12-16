"""Cache three tree channels and a bag. No held-out outcome is read here."""
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
from wirevm.tools.brain_similarity import Tracks, combine

WORK = Path(os.environ['E71'])
NLU = Path('../soplang-nlu')
DIST = WORK/'dist'
WIDTH = 2048
CHANNELS = 'BKDN'


def init():
    global compiler, reader
    compiler = Tracks(NLU,json.loads((DIST/'vocab.json').read_text()),
                      np.load(DIST/'vec128.f16.npy'))
    from decode import Reader
    folder = subprocess.check_output(['node','--input-type=module','-e',
        "import {installedModel} from './strategies/brainvss/index.mjs'; console.log(installedModel)"],cwd=NLU,text=True)
    reader = Reader(folder.strip(),1,fast=True)
    assert reader.D==1024


def kinds(x):
    reader.prepare(x['words'],x['gaps'],x['post'])
    return reader.kap.detach().numpy()


def encode(path):
    texts = []
    n = sum(1 for _ in path.open())
    points = np.zeros((4,n,WIDTH),dtype=np.float32)
    missing = 0
    with path.open() as f:
        for i,line in enumerate(f):
            x = json.loads(line)
            texts.append(x['text'])
            tree = x['tree']
            if x['words']:
                points[2,i] = compiler.bag(x['words'])
            if not tree:
                missing += 1
                continue
            assert tree['words']==[w.lower() for w in x['words']]
            points[0,i] = compiler.content(tree)
            points[1,i] = compiler.kinds(tree,kinds(x))
            points[3,i] = compiler.neighborhood(tree)
    assert len(set(texts))==n
    assert np.isfinite(points).all()
    np.save(path.with_suffix('.npy'),points)
    path.with_suffix('.texts').write_text(json.dumps(texts))
    print(path.stem,n,missing,flush=True)


class Bank:
    def __init__(self,name):
        folder = WORK/'parts' if name=='event' and (WORK/'parts').exists() else WORK
        blocks = sorted(folder.glob(name+'*.texts'))
        assert blocks
        self.ids = {}
        self.rows = []
        for block in blocks:
            texts = json.loads(block.read_text())
            cache = np.load(block.with_suffix('.npy'),mmap_mode='r')
            assert cache.shape==(4,len(texts),WIDTH)
            for i,text in enumerate(texts):
                self.ids[text] = len(self.rows)
                self.rows.append(cache[:,i])
        assert len(self.ids)==len(self.rows)

    def __call__(self,arm,text):
        b,k,d,n = self.rows[self.ids[text]]
        if arm=='B':
            return b
        if arm=='D':
            return d
        if arm=='C':
            return combine(b,k)
        if arm=='E':
            return combine(b,n)
        raise KeyError(arm)

    def cosine(self,arm,a,b):
        x,y = self(arm,a),self(arm,b)
        return float(x @ y) if x.any() and y.any() else -1.


if __name__=='__main__':
    files = [p for name in sys.argv[1:] for p in sorted(WORK.glob(name+'*.jsonl'))]
    assert files
    with ProcessPoolExecutor(min(len(files),6),initializer=init) as pool:
        list(pool.map(encode,files))
