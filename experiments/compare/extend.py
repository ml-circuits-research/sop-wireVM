"""Continue each of the six wire models until its first non-improving dev pass."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, os, time
import torch
from safetensors.torch import load_file,save_file
from train import (ARMS,SMALL,DEST,HERE,Comparison,arrays,EditorPolicy,loss,source,
                   sha,selection,released,require_fit_checks,signature)
from evaluate import evaluate
from distribute import pack_wire,archive

OUT=DEST/'continued'
RATES={'wireVSS':.0008*.12,'toolVSS':.0016*.12}
def save(path,data):
    temp=path.with_suffix('.new')
    temp.write_text(json.dumps(data,indent=2)+'\n')
    os.replace(temp,path)

def folder(arm,mode):
    return OUT/(arm+'-'+mode)

def signature_now(arm):
    return dict(signature(arm),continuation=sha(Path(__file__)),
                evaluation={p:sha(HERE/p) for p in ('inference.mjs','scoring.mjs','test-runner.mjs','evaluate.py')})

def fit_epoch(m,opt,data,epoch,label):
    t=time.monotonic()
    m.train()
    aggregate=torch.zeros(4,device='cuda')
    decisions=turns=0
    for step,indices in enumerate(data.order(False,epoch-1),1):
        opt.zero_grad(set_to_none=True)
        value,stats,count=loss(m,data.batch(indices))
        value.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True)
        opt.step()
        aggregate+=stats
        decisions+=count
        turns+=len(indices)
        if step%1000==0:print(label,epoch,step,round(time.monotonic()-t,1),flush=True)
    a,b,h,q=aggregate.cpu().tolist()
    return dict(nll=(a+b)/decisions,steps=decisions,turns=turns,correct=int(h),
                teacher_forced_exact=int(q),seconds=time.monotonic()-t)

def old(arm,mode,k):
    return json.loads((DEST/arm/f'{mode}-pass{k}-dev.json').read_text())

def path_at(arm,mode,k):
    return DEST/arm/f'{mode}-pass{k}.safetensors' if k<=3 else folder(arm,mode)/f'pass{k}.safetensors'

def score(d):return d['scores']['all']['success']

def measure(arm,mode,k,workers):
    root=folder(arm,mode)
    name=arm+'-'+mode
    info,c=source(arm)
    path=path_at(arm,mode,k)
    out=root/f'pass{k}.zip'
    files,_=pack_wire(mode,load_file(path),dict(c,dataset=info['menu']))
    archive(out,files)
    trial=dict(arm=arm,path=str(out),sha256=sha(out),dataset=info['menu'])
    stats=evaluate(mode,workers,trial)
    stats.update(epoch=k,weights=sha(path))
    save(root/f'pass{k}-dev.json',stats)
    print('evaluated',name,k,score(stats),flush=True)
    return stats

def curve(arm,mode):
    root=folder(arm,mode)
    rows=[old(arm,mode,k) for k in range(1,4)]
    k=4
    while (p:=root/f'pass{k}-dev.json').exists():
        row=json.loads(p.read_text())
        assert row['weights']==sha(path_at(arm,mode,k)) and row['sha256']==sha(root/f'pass{k}.zip')
        assert row['scores']['all']['total']==rows[0]['scores']['all']['total']
        rows.append(row)
        k+=1
    return rows

def finish(arm,mode,rows):
    best=max(rows,key=score)
    path=path_at(arm,mode,best['epoch'])
    assert sha(path)==best['weights'] and score(rows[-1])<=score(rows[-2])
    info=dict(model=mode,arm=arm,epoch=best['epoch'],rate=RATES[mode],weights=best['weights'],
        archive=best['sha256'],counts=[score(d) for d in rows],total=best['scores']['all']['total'],
        common=best['scores']['ordinary'],implementation=signature_now(arm))
    save(folder(arm,mode)/'selection.json',info)
    print('selected',arm,mode,info['counts'],'pass',info['epoch'],flush=True)

def train_pass(arm,mode,k,c,data):
    root=folder(arm,mode)
    if (root/f'pass{k}-training.json').exists():
        record=json.loads((root/f'pass{k}-training.json').read_text())
        assert record['weights']==sha(path_at(arm,mode,k)) and record['implementation']==signature_now(arm)
        return
    torch.manual_seed(731)
    m=EditorPolicy(mode,catalog=c).cuda()
    previous=path_at(arm,mode,k-1)
    m.load_state_dict(load_file(previous))
    opt=torch.optim.AdamW(m.parameters(),lr=RATES[mode],weight_decay=.01,fused=True)
    if k>4:
        old_state=root/f'pass{k-1}.pt'
        prev=json.loads((root/f'pass{k-1}-training.json').read_text())
        assert prev['optimizer']==sha(old_state) and prev['weights']==sha(previous)
        opt.load_state_dict(torch.load(old_state,map_location='cuda',weights_only=True))
    print('training',arm,mode,k,time.ctime(),flush=True)
    stats=fit_epoch(m,opt,data,k,root.name)
    assert stats['turns']==(864502 if arm=='baseline' else 904035)
    path=path_at(arm,mode,k)
    lineage=dict(model=mode,arm=arm,epoch=k,parent=sha(previous),train=stats,implementation=signature_now(arm))
    save_file(m.state_dict(),str(path),metadata=dict(epoch=str(k),lineage=json.dumps(lineage,sort_keys=True)))
    state=root/f'pass{k}.pt'
    torch.save(opt.state_dict(),state)
    save(root/f'pass{k}-training.json',dict(lineage,weights=sha(path),optimizer=sha(state)))
    print('trained',arm,mode,k,round(stats['seconds'],2),flush=True)

def choose():
    rows=[json.loads((folder(a,m)/'selection.json').read_text()) for a in ARMS for m in SMALL]
    main={}
    for m in SMALL:
        group=[r for r in rows if r['model']==m]
        assert {r['common']['total'] for r in group}=={19703}
        main[m]=max(group,key=lambda r:r['common']['success'])['arm']
    totals={a:sum(max(r['counts']) for r in rows if r['arm']==a) for a in ('plain','typed')}
    save(OUT/'choice.json',dict(main=main,language=max(totals,key=totals.get),combined=totals))

def main(workers):
    require_fit_checks()
    data={}
    live=[(a,m) for a in ('typed','plain','baseline') for m in ('toolVSS','wireVSS')]
    for a,m in live:
        folder(a,m).mkdir(parents=True,exist_ok=True)
        assert released(a,m)['epoch']==3 and selection(a,m)['epoch']==3
    jobs={}
    with ThreadPoolExecutor(1) as pool:
        while live:
            for a,m in live.copy():
                key=(a,m)
                if key in jobs:
                    if not jobs[key].done():continue
                    jobs.pop(key).result()
                rows=curve(a,m)
                if score(rows[-1])<=score(rows[-2]):
                    finish(a,m,rows)
                    live.remove(key)
                    continue
                if a not in data:
                    c,raw=arrays(a,'wire')
                    data[a]=(c,Comparison(c,raw))
                k=len(rows)+1
                train_pass(a,m,k,*data[a])
                jobs[key]=pool.submit(measure,a,m,k,workers)
            if jobs and all(key in jobs for key in live):
                from concurrent.futures import wait,FIRST_COMPLETED
                wait(jobs.values(),return_when=FIRST_COMPLETED)
    choose()

if __name__=='__main__':main(14)
