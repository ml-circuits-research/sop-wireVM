"""Offline, first three passes of the published typed control, changing the wire view only."""
import json, os, sys
from pathlib import Path
from functools import partial
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from safetensors.torch import load_file
from train import (DEST, HERE, PASSES, SMALL, arrays, Comparison, details, require_fit_checks,
                   run, sha, source)
from extend import save, score, signature_now
from distribute import pack_wire, archive
from evaluate import evaluate

CONTROL=Path(os.environ['CONTROL']).resolve()
ARM='symbols'
FOLDER=DEST/ARM
WORKERS=int(os.environ.get('WORKERS','10'))

def evaluate_one(name,mode,path,dataset,test,rename=False):
    result=FOLDER/(name+'.json')
    metadata=dict(sha256=sha(path),rename=rename,arm='typed',path=str(path),dataset=dataset,test=test)
    if result.exists():
        r=json.loads(result.read_text())
        assert r['sha256']==metadata['sha256'] and r['rename']==rename and r['dataset']==dataset
        assert r['implementation']==signature_now(ARM)
        return r
    r=evaluate(mode,WORKERS,metadata)
    r.update(rename=rename,dataset=dataset,implementation=signature_now(ARM))
    save(result,r)
    print('measured',name,r['scores']['ordinary'],r.get('strata'),flush=True)
    return r

def control():
    meta=json.loads((CONTROL/'preview/manifest.json').read_text())
    for mode in SMALL:
        stem='typed-'+mode
        item=next(r for r in meta['items'] if r['name']==stem)
        binary=CONTROL/'preview/build'/(stem+'.zip')
        original=json.loads((HERE/'results/continued'/(stem+'-test.json')).read_text())
        assert sha(binary)==original['sha256']
        for rename in [False,True]:
            name='control-'+mode+('-renamed' if rename else '-test')
            r=evaluate_one(name,mode,binary,item['dataset'],True,rename)
            if not rename:
                assert r['scores']==original['scores'] and r['content']==original['content']

class Matched(Comparison):
    def order(self,valid,epoch):
        # Preserve the published order even when removing a cue shortens one input.
        actual=self.lens
        try:
            self.lens=self.control_lengths
            return super().order(valid,epoch)
        finally:self.lens=actual

def fit():
    require_fit_checks()
    meta,c=source(ARM)
    ref=json.loads((CONTROL/'typed/prepared.json').read_text())
    for key in ('revision','stream','dataset','modules','counts'):
        assert meta[key]==ref[key],key
    assert sha(CONTROL/'typed/wire.npz')==ref['arrays']['wire.npz']
    menu,d=arrays(ARM,'wire')
    with np.load(CONTROL/'typed/wire.npz') as original:
        for key in ('module','dev','weights'):
            assert np.array_equal(original[key],d[key])
        assert np.array_equal(original['gold'][:,[0,2]],d['gold'][:,[0,2]])
        lengths=original['lens']
    data=Matched(menu,d)
    data.control_lengths=lengths
    assert len(data.indices(False,0))==904035 and len(data.indices(True,0))==20604
    print('verified',meta['stream'],'changed marker counts',sum(lengths!=d['lens']),flush=True)
    def check(mode):
        rows=[]
        for ep in range(1,PASSES+1):
            name=mode+'-pass'+str(ep)
            path=FOLDER/(name+'.zip')
            files,_=pack_wire(mode,load_file(FOLDER/(name+'.safetensors')),dict(menu,dataset=meta['menu']))
            if not path.exists():archive(path,files)
            rows.append(evaluate_one(name+'-dev',mode,path,meta['menu'],False))
        best=max(range(len(rows)),key=lambda i:score(rows[i]))
        path=FOLDER/(mode+'-pass'+str(best+1)+'.zip')
        save(FOLDER/(mode+'-choice.json'),dict(epoch=best+1,scores=[score(r) for r in rows],sha256=sha(path)))
        for rename in (False,True):
            evaluate_one(mode+('-renamed' if rename else '-test'),mode,path,meta['menu'],True,rename)
    with ThreadPoolExecutor(1) as pool:
        jobs=[]
        for mode in SMALL:
            final=FOLDER/(mode+'-fit.json')
            if not final.exists() or len(json.loads(final.read_text()))<PASSES:
                run(mode,PASSES,data,catalog=menu,folder=FOLDER,metadata=partial(details,ARM),keep_passes=True)
            jobs.append(pool.submit(check,mode))
        for j in jobs:j.result()

def link_inputs():
    # Mutable output stays separate. Only read frozen runtime assets and control data.
    assert DEST.resolve()!=CONTROL
    for file in ('typed/menu.json','paired.jsonl','packed.json','preview'):
        source_path=CONTROL/file
        destination=DEST/file
        destination.parent.mkdir(parents=True,exist_ok=True)
        if not destination.exists():destination.symlink_to(source_path)
        assert destination.samefile(source_path)

if __name__=='__main__':
    link_inputs()
    {'fit':fit,'control':control}[sys.argv[1]]()
