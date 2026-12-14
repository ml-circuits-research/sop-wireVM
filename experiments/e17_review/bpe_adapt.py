"""Apply the same two E16 practice passes to BPE, keeping adaptation inputs and IDs paired."""
from bpe import *

def run(wave):
    records=json.loads((root/'bpe-practice.json').read_text())
    torch.manual_seed(37)
    rng=random.Random(37)
    torch.set_num_threads(1)
    cfg,weights=archive.unpack(out/f'wave-{wave}.zip')
    assert cfg['tokenizer']==(cache/'tokenizer.json').read_text()
    net=WireLM(**params).to(device)
    net.load_state_dict(weights)
    opt=torch.optim.AdamW(net.parameters(),lr=.00015,betas=(.9,.98),weight_decay=.04,fused=device=='cuda')
    log=[]
    step=0
    for phase,lr in [('mixed',.00015),('focused',.00008)]:
        names=[name for name in records if phase=='mixed' or records[name]['practice']]
        result=fit(net,opt,names,records,20,step,rng,lr)
        step=result['step']
        assert result['items']==(189513 if phase=='mixed' else 73354)
        result.update(phase=phase,lr=lr,distribution=export(net,f'wave-{wave}-{phase}'))
        log.append(result)
        write(root/f'wave-{wave}/bpe-adapt.json',log)
        print(result,flush=True)
if __name__=='__main__':
    import sys
    wave=int(sys.argv[1])
    (root/f'wave-{wave}').mkdir(exist_ok=True)
    run(wave)
