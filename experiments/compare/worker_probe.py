"""A real, no-update pair through the host launcher. Verify outputs before success."""
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
import torch
from train import (ARMS, DEST, SMALL, Comparison, EditorPolicy, arrays, checksum, loss,
                   released, require_fit_checks, sha, signature)
from extend import OUT, folder, save, signature_now

def probe():
    require_fit_checks()
    menu,raw=arrays('plain','wire')
    data=Comparison(menu,raw)
    batch=data.order(False,0)[0]
    assert len(batch) and not data.dev[batch].any()
    results={}
    for mode in SMALL:
        torch.manual_seed(731)
        model=EditorPolicy(mode,catalog=menu).cuda().eval()
        before=checksum(model)
        with torch.no_grad():
            value=float(loss(model,data.batch(batch))[0])
        after=checksum(model)
        if not math.isfinite(value) or after!=before:
            raise RuntimeError('Invalid forward pass or unexpected parameter change')
        results[mode]=dict(before=before,after=after,loss=value)
        print('wirevm checked',mode,len(batch),flush=True)
    return dict(arm='plain',requests=len(batch),updates=0,models=results,
                source=sha(DEST/'plain/prepared.json'))

def verify(stage):
    if stage=='probe':return probe()
    if stage=='check':
        for arm in ARMS:
            if json.loads((DEST/(arm+'-check.json')).read_text())['signature']!=signature(arm):
                raise ValueError('Preflight mismatch')
        return {arm:sha(DEST/(arm+'-check.json')) for arm in ARMS}
    if stage=='train':
        return {arm:{mode:released(arm,mode)['epoch'] for mode in SMALL} for arm in ARMS}
    if stage!='continue':raise ValueError('Unknown stage')
    for arm in ARMS:
        for mode in SMALL:
            selected=json.loads((folder(arm,mode)/'selection.json').read_text())
            if selected['implementation']!=signature_now(arm):
                raise ValueError('Selection mismatch')
    return json.loads((OUT/'choice.json').read_text())

if __name__=='__main__':
    stage=sys.argv[1]
    stats=verify(stage)
    save(DEST/'worker'/(stage+'.json'),dict(stage=stage,finished=time.time(),
         code=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
         oom_score_adj=int(Path('/proc/self/oom_score_adj').read_text()),
         memory_limit=os.environ['PYTORCH_CUDA_ALLOC_CONF'],result=stats))
