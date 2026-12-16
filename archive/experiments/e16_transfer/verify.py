"""Audit each new CSV shard and compute training wire totals independently."""
import sys,time,csv,json
from pathlib import Path
from collections import Counter
from hashlib import sha256
from mine import root,panels,norm
sys.path.insert(0,str(root.parent/'e11_scale'))
from data_check import verify
from wirevm import corpus
from wirevm.stream import convert

def volume(name,held):
    c=Counter()
    for _,split,ts in corpus.load(name):
        if split!='train' or not all(all(t['circuits']) for t in ts): continue
        turns=convert(ts)
        if not any(t['role']=='assistant' for t in turns):continue
        c['items']+=1
        for t in turns:
            if t['role']=='user' and norm(t['text']) in held:c['panel_hits']+=1
            n=len(t['circuits'])
            wires=sum(1+s.count('\n') for s in t['circuits'])
            c['wires']+=wires
            c['circuits']+=n
            if t['role']=='assistant':
                c['target_wires']+=wires
                c['target_circuits']+=n
                c['positions']+=wires+n+1
    return dict(c)
if __name__=='__main__':
    report=root/'audit.json'
    held=panels()
    data=json.loads(report.read_text()) if report.exists() else {}
    for i in range(32,145):
        name=f'scale-soda-{i:04d}'
        folder=corpus.folder(name)
        if name in data:
            with (folder/'manifest.csv').open() as f:
                assert data[name]['sha256']==next(csv.DictReader(f))['sha256']
            for _ in corpus.load(name):pass
            continue
        v=verify(name)
        assert v['max_lines']<=1000 and v['sop_exact']==v['valid']==v['tokens_exact']==v['native']['valid'] and not v['native']['invalid']
        v['training']=volume(name,held)
        assert v['training']['wires']==v['train_wires']
        data[name]=v
        tmp=report.with_suffix('.tmp')
        tmp.write_text(json.dumps(data,indent=2)+'\n')
        tmp.replace(report)
        print(name,v['training'],flush=True)
