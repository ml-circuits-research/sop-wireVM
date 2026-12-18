"""One resumable FunctionGemma run, validating the exported model on autonomous dev sessions."""
from pathlib import Path
import json, math, os, shutil, subprocess, sys, time
import torch
from safetensors.torch import save_file
from train import DEST, HERE, arrays, details, sha, source, require_fit_checks
from extend import OUT, save, signature_now
from distribute import archive
import gemma_export as ge
from wirevm.tools.editor_limits import LIMITS

BASE=OUT/'language'
WORK=BASE/'work'
TRIAL=WORK/'compare'
LABEL='toolLLM - Modified FunctionGemma 270M - WireVM comparison'
PARTS=4
# A restart snapshot costs one local write. Only the original quarter-pass
# boundaries produce scored candidates and affect early stopping.
RECOVERY_STEPS=100

def rate(step,total):
    warm=min(200,total//10)
    if step<warm:return 5e-5*step/warm
    t=min(1,(step-warm)/(total-warm))
    return 5e-5*(.15+.85*.5*(1+math.cos(math.pi*t)))

def stages(total):
    return [round(total*i/PARTS) for i in range(1,PARTS+1)]

def setup(arm):
    (TRIAL/'preview/build/gemma').mkdir(parents=True,exist_ok=True)
    (TRIAL/arm).mkdir(exist_ok=True)
    for f in ['packed.json',arm+'/menu.json','preview/manifest.json',
              'preview/build/knowledge','preview/build/kernels.wasm']:
        if not (TRIAL/f).exists():(TRIAL/f).symlink_to((DEST/f).resolve())
        assert (TRIAL/f).samefile(DEST/f)
    return TRIAL/arm

def convert(arm,cp):
    folder=setup(arm)
    raw=BASE/(str(cp['step'])+'.safetensors')
    assert sha(raw)==cp['weights']
    shutil.copyfile(raw,folder/'gemma.safetensors')
    output=ge.quantize(ge.convert(folder=folder,label=LABEL),'Q5_0')
    info,c=source(arm)
    epoch=cp['epoch']
    line=json.loads(details(arm,'toolLLM',epoch,epoch)['lineage'])
    line.update(updates=cp['step'],per_pass=cp['per_pass'],presentations=cp['presentations'],
                trainer=cp['implementation'],weights=cp['weights'])
    meta=dict(name=LABEL,arm=arm,lineage=line,limits=LIMITS,arguments=ge.action_contract(c),
              dataset=info['menu'],gguf=output.name,bytes=output.stat().st_size,sha256=sha(output),parts=[])
    save(TRIAL/'preview/build/gemma/model.json',meta)
    return meta

def bundle(arm,cp):
    dest=BASE/'bundle'
    dest.mkdir(exist_ok=True)
    # Publish the exact quantized bytes scored by the server, even on resume.
    run=BASE/str(cp['step'])
    meta=json.loads((run/'model.json').read_text())
    model=run/meta['gguf']
    assert meta['arm']==arm and meta['lineage']['weights']==cp['weights']
    assert sha(model)==meta['sha256']
    assert meta['sha256']==cp['validation']['sha256']
    docs=ge.notices()
    with model.open('rb') as f:
        while block:=f.read(48*1024*1024):
            path=dest/f'toolLLM-{len(meta["parts"])+1:02}.zip'
            archive(path,{**docs,'modified.gguf.part':block})
            meta['parts'].append(dict(name=path.name,bytes=path.stat().st_size,sha256=sha(path)))
    # Final evaluation follows the same path as the six small editions.
    release=DEST/arm/meta['gguf']
    if not release.exists():release.symlink_to(model.resolve())
    assert sha(release)==meta['sha256']
    save(dest/'model.json',meta)
    save(BASE/'selection.json',cp)

def validate(arm,cp):
    start=time.monotonic()
    meta=convert(arm,cp)
    run=BASE/str(cp['step'])
    run.mkdir(exist_ok=True)
    shutil.copyfile(TRIAL/arm/meta['gguf'],run/meta['gguf'])
    assert sha(run/meta['gguf'])==meta['sha256']
    save(run/'model.json',meta)
    trial=dict(dataset=meta['dataset'],arm=arm,sha256=meta['sha256'])
    report=BASE/(str(cp['step'])+'-dev.json')
    subprocess.run([sys.executable,str(HERE/'language.py'),'dev',json.dumps(trial),str(report.resolve())],
                   env=dict(os.environ,DR=str(WORK.resolve())),check=True)
    result=json.loads(report.read_text())
    assert result['scores']['all']['total']==20604 and result['sha256']==meta['sha256']
    return dict(cp,validation=result,validation_seconds=time.monotonic()-start)

def persist(path,write):
    """Publish only a complete file, including across a hard power loss."""
    tmp=path.with_suffix(path.suffix+'.new')
    write(tmp)
    with tmp.open('rb') as f:os.fsync(f.fileno())
    os.replace(tmp,path)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def checkpoint(m,opt,record,*,score=True):
    weights={k:p.detach().cpu().contiguous() for k,p in m.named_parameters() if p.requires_grad}
    if score:
        path=BASE/(str(record['step'])+'.safetensors')
        persist(path,lambda tmp:save_file({k:p.bfloat16() for k,p in weights.items()},str(tmp)))
        record=dict(record,weights=sha(path))
    payload=dict(record=record,weights=weights,optimizer=opt.state_dict(),
                 cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state())
    persist(BASE/'resume.pt',lambda tmp:torch.save(payload,tmp))
    return record

def needs_validation(cp,rows):
    return bool(cp and 'weights' in cp and (not rows or rows[-1]['step']!=cp['step']))

def resume(m,opt,implementation):
    saved=torch.load(BASE/'resume.pt',map_location='cpu',weights_only=True)
    cp=saved['record']
    assert cp['implementation']==implementation
    pos=(cp['step']-1)%cp['per_pass']+1
    assert ('weights' in cp)==(pos in stages(cp['per_pass']))
    if 'weights' in cp:assert sha(BASE/(str(cp['step'])+'.safetensors'))==cp['weights']
    missing,unexpected=m.load_state_dict(saved['weights'],strict=False)
    assert not unexpected and set(missing)=={'model.embed_tokens.weight','lm_head.weight'}
    opt.load_state_dict(saved['optimizer'])
    torch.set_rng_state(saved['cpu'])
    torch.cuda.set_rng_state(saved['cuda'])
    return cp

def train():
    from gemma_fit import foundation_model,batches,calculate
    require_fit_checks()
    arm=json.loads((OUT/'choice.json').read_text())['language']
    assert arm in ('plain','typed')
    menu,data=arrays(arm,'language')
    assert menu['languageTokens']==LIMITS['languageTokens']==4096
    setup(arm)
    implementation=dict(**signature_now(arm),trainer=sha(Path(__file__)),exporter=sha(Path(ge.__file__)),
                        choice=sha(OUT/'choice.json'),inputs=source(arm)[0]['arrays']['language.npz'])
    torch.manual_seed(731)
    m=foundation_model()
    embed=m.get_input_embeddings()
    assert embed.weight.data_ptr()==m.lm_head.weight.data_ptr()
    embed.weight.requires_grad_(False)
    params=[p for p in m.parameters() if p.requires_grad]
    for p in params:p.data=p.data.float()
    assert sum(p.numel() for p in params)==100326016
    opt=torch.optim.AdamW(params,lr=5e-5,betas=(.9,.95),weight_decay=.01,fused=True)
    total=len(batches(data,False,0))
    print(arm,total,stages(total),flush=True)
    history=BASE/'progress.json'
    rows=json.loads(history.read_text()) if history.exists() else []
    cp=resume(m,opt,implementation) if (BASE/'resume.pt').exists() else None
    assert not rows or cp and rows[-1]['step']<=cp['step']
    step=cp['step'] if cp else 0
    presentations=cp['presentations'] if cp else 0
    while True:
        if needs_validation(cp,rows):
            rows.append(validate(arm,cp))
            persist(history,lambda tmp:tmp.write_text(json.dumps(rows,indent=2)+'\n'))
            print('dev',step,rows[-1]['validation']['scores'],flush=True)
        if len(rows)>1:
            prev,now=[r['validation']['scores']['all']['success'] for r in rows[-2:]]
            if now<=prev:
                bundle(arm,rows[-2])
                return
        ep,start=divmod(step,total)
        end=next(x for x in stages(total) if x>start)
        order=batches(data,False,ep)
        assert len(order)==total and sum(map(len,order))==904035
        m.train()
        partial=cp if cp and 'weights' not in cp else {}
        t=time.monotonic()-partial.get('seconds',0)
        tokens=partial.get('train_tokens',0)
        nll=partial.get('train_nll',0)*tokens
        def record():
            return dict(arm=arm,step=step,epoch=ep+1,per_pass=total,implementation=implementation,
                        presentations=presentations,seconds=time.monotonic()-t,
                        train_tokens=tokens,train_nll=float(nll/tokens))
        for ids in order[start:end]:
            step+=1
            opt.param_groups[0]['lr']=rate(step,total)
            opt.zero_grad(set_to_none=True)
            value,n=calculate(m,data,ids,True)
            norm=torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True)
            opt.step()
            nll+=value*n
            tokens+=n
            presentations+=len(ids)
            if (step==5 or step%RECOVERY_STEPS==0) and step<ep*total+end:
                checkpoint(m,opt,record(),score=False)
                print('recovery',step,flush=True)
            if step in (1,5) or step%20==0:
                print('update',step,presentations,'loss',float(nll/tokens),'norm',float(norm),
                      'seconds',round(time.monotonic()-t,1),flush=True)
        cp=checkpoint(m,opt,record())
        print('saved',step,flush=True)

if __name__=='__main__':
    if sys.argv[1:2]==['dev']:
        from evaluate import evaluate
        save(Path(sys.argv[3]),evaluate('toolLLM',int(os.getenv('LLAMA_SLOTS','16')),json.loads(sys.argv[2])))
    else:train()
