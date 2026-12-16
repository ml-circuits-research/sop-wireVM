"""Continue the unmodified first nine waves with four SODA modules before adding any exercises."""
import argparse
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import torch
from wirevm import distribution

root=Path(__file__).parent


def extend(models):
    src=models/'vsa-scale-9'
    dest=models/'control'/'vsa-scale-10'
    dest.mkdir(parents=True,exist_ok=True)
    report=root/'pure-10'
    report.mkdir(exist_ok=True)
    old=src/'training.pt'
    state=torch.load(old,map_location='cpu',weights_only=True)
    history=state['report']
    assert len(history['episodes'])==9 and state['completed']==sorted(f'0/{n*4}' for n in range(9))
    assert [set(s['sources']) for s in history['episodes']]==[set(history['planned'][n:n+4]) for n in range(0,36,4)]
    plan=history['planned'][:36]+[f'scale-soda-{i:04d}' for i in range(28,32)]
    history['planned']=plan
    if not (dest/'training.pt').exists():
        torch.save(state,dest/'training.tmp')
        (dest/'training.tmp').replace(dest/'training.pt')
    (dest/'vocab.json').write_text(json.dumps(state['vocab']))
    shutil.copy(src/'decodeNL.zip',dest/'decodeNL.zip')
    del state
    subprocess.run([sys.executable,'-m','wirevm.stream','--resume','--models',dest,'--report',report/'train.json',
                    '--data',','.join(plan)],check=True)
    bundle=models/'control'/'chat-vsa-10.zip'
    doc=distribution.build(dest,bundle)
    assert doc['epoch']==10
    (report/'package.json').write_text(json.dumps(doc,indent=2)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    args=ap.parse_args()
    extend(args.models)
