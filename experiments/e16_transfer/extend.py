"""Resume E11 pure-10 through the remaining SODA training split, with immutable stage exports."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,torch,zipfile
from wirevm import distribution
root=Path(__file__).resolve().parent
last=145
def write(path,doc):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(doc,indent=2)+'\n')
    tmp.replace(path)
def configure(models,dest):
    src=models/'control/vsa-scale-10'
    dest.mkdir(parents=True,exist_ok=True)
    state=torch.load(src/'training.pt',map_location='cpu',weights_only=True)
    report=state['report']
    assert report==json.loads((root.parent/'e11_scale/pure-10/train.json').read_text())
    assert len(report['episodes'])==10 and state['completed']==sorted(f'0/{n*4}' for n in range(10))
    assert len(report['planned'])==40 and report['planned'][-1]=='scale-soda-0031'
    plan=report['planned']+[f'scale-soda-{i:04d}' for i in range(32,last)]
    report['planned']=plan
    if not (dest/'training.pt').exists():
        torch.save(state,dest/'training.tmp')
        (dest/'training.tmp').replace(dest/'training.pt')
    (dest/'vocab.json').write_text(json.dumps(state['vocab']))
    shutil.copy(models/'decoder-scale/decodeNL.zip',dest/'decodeNL.zip')
    return plan

def snapshot(dest,idx):
    tag=f'wave-{idx:02d}'
    path=dest.parent/tag
    path.mkdir(exist_ok=True)
    report=root/tag
    report.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest/'assistant.zip') as z:
        cfg=json.loads(z.read('config.json'))
    assert cfg['epoch']==idx
    for name in ['assistant.zip','decodeNL.zip']:
        tmp=path/(name+'.tmp')
        shutil.copy(dest/name,tmp)
        tmp.replace(path/name)
    doc=distribution.build(path,path/'chat.zip')
    assert doc['epoch']==idx
    write(report/'package.json',doc)
    print('saved',tag,doc['bundle_sha256'],flush=True)

def main(models,options=()):
    dest=models/'e16/current'
    plan=configure(models,dest)
    if not (root/'wave-10/package.json').exists():
        base=dest.parent/'start'
        base.mkdir(exist_ok=True)
        shutil.copy(models/'control/vsa-scale-10/assistant.zip',base/'assistant.zip')
        shutil.copy(dest/'decodeNL.zip',base/'decodeNL.zip')
        snapshot(base,10)
    if (dest/'assistant.zip').exists():
        prev=torch.load(dest/'training.pt',map_location='cpu',weights_only=True)
        idx=len(prev['completed'])
        if not (root/f'wave-{idx:02d}/package.json').exists():
            snapshot(dest,idx)
        write(root/'train.json',prev['report'])
        del prev
    cmd=[sys.executable,'-m','wirevm.stream','--resume','--models',str(dest),'--report',str(root/'train.json'),
         '--wait','3600','--data',','.join(plan),*options]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True) as proc:
        for line in proc.stdout:
            print(line,end='',flush=True)
            if line.startswith('checkpoint '):
                idx=len(json.loads((root/'train.json').read_text())['episodes'])
                snapshot(dest,idx)
        if proc.wait():raise RuntimeError('training interrupted, rerun to resume')
    doc=json.loads((root/'train.json').read_text())
    assert set(s for e in doc['episodes'] for s in e['sources'])==set(plan)
    print('completed',len(doc['episodes']),flush=True)
if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2:])
