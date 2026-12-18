"""One temporary representation for each released wire. No additional labels."""
from pathlib import Path
import json,os,subprocess
import numpy as np
from train import arrays,sha,DEST,require_fit_checks
from wirevm.tools.editor_policy import BINS
from extend import save
HERE=Path(__file__).parent.resolve()
ROOT=Path(os.environ['R'])
BANK=ROOT/'bank'
def main():
    require_fit_checks()
    menu,d=arrays('typed','wire')
    BANK.mkdir(exist_ok=True)
    size=len(menu['public'])
    spec=dict(constants=size,positions=menu['positions'],bins=BINS)
    d['sizes'].astype('<u4').tofile(BANK/'sizes')
    d['features'].astype('<u4').tofile(BANK/'triples')
    subprocess.run(['node',str(HERE/'recode.mjs'),str(BANK),json.dumps(spec)],check=True)
    p=np.fromfile(BANK/'positions',dtype='<i4')
    assert (p[1:1+size]==np.arange(size)).all()
    for a in range(0,len(d['lens']),20000):
        lens=d['lens'][a:a+20000]
        index=int(d['lens'][:a].sum())
        w=d['wire'][index:index+lens.sum()]
        expected=np.arange(len(w))-np.repeat(lens.cumsum()-lens,lens)+size
        assert ((p[w]==expected)|(p[w]==-1)).all()
    report=dict(config=spec,requests=len(d['lens']),steps=len(d['gold']),input=sha(DEST/'typed/wire.npz'),
                source={f:sha(HERE/f) for f in ('recode.mjs','space.mjs','recode.py')},
                arrays={k:sha(BANK/k) for k in ('separate','linked','edge','starts','positions')})
    save(BANK/'verified.json',report)
    print(report)
if __name__=='__main__':main()
