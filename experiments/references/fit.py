"""Fresh paired fits. Evaluate each shipped archive before admitting the next pass."""
import json,math,os,time,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import torch
from safetensors.torch import save_file,load_file
from train import DEST,SMALL,sha,require_fit_checks,signature,loss,checksum
from extend import save
from model import References,make
from recode import ROOT,HERE,BANK
from parity import pack
from report import stream,summarize

def signature_for(variant,seed):
    inputs=['propagation.py','propagation.mjs','model.py','recode.py','space.mjs','recode.mjs','fit.py','network.mjs','parity.py','runner.mjs','report.py']
    return dict(seed=seed,variant=variant,native=signature('typed'),source={k:sha(HERE/k) for k in inputs},
                replay=sha(DEST/'typed/prepared.json'),bank=sha(BANK/'verified.json'),
                scorer={k:sha(HERE.parent/'compare'/k) for k in ('scoring.mjs','inference.mjs','evaluate.py')})

def durable(path,writer):
    tmp=path.with_suffix('.part')
    writer(tmp)
    with tmp.open('rb') as f:os.fsync(f.fileno())
    os.replace(tmp,path)
    fd=os.open(path.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def validate(record,path):
    target=path/'development.json'
    if target.exists():
        r=json.loads(target.read_text())
        assert r['archive']==record['archive'] and r['epoch']==record['epoch']
        return r
    t=time.monotonic()
    print('wirevm evaluating',path,flush=True)
    trial=dict(variant=record['variant'],path=str(path/'model.zip'),sha256=record['archive'],dataset=sha(DEST/'typed/menu.json'))
    def save_rows():
        with (path/'development.jsonl').open('w') as f:
            for row in stream(trial,workers=int(os.environ.get('EVALUATORS','12'))):
                f.write(json.dumps(row,ensure_ascii=False)+'\n')
                yield row
    report=summarize(save_rows())
    assert report['groups']['all']['total']==20604 and report['groups']['ordinary']['total']==19703
    report.update(epoch=record['epoch'],archive=record['archive'],seconds=time.monotonic()-t)
    save(target,report)
    print('evaluated',path,report['groups']['all']['success'],round(report['seconds'],1),flush=True)
    return report

def rate(step,steps):
    # The longest observed selection ran seven passes. Stretch the original
    # three-pass cosine over twice that observed span and hold the floor.
    peak=300
    if step<=peak:return step/peak
    fraction=min(1,(step-peak)/(14*steps-peak))
    return .12+.88*.5*(1+math.cos(math.pi*fraction))

class Fit:
    def __init__(self,mode,variant,seed,data):
        self.mode,self.data=mode,data
        self.name=variant+'-'+mode
        self.root=ROOT/('seed-'+str(seed))/self.name
        self.root.mkdir(parents=True,exist_ok=True)
        self.spec=signature_for(variant,seed)
        torch.manual_seed(seed)
        self.net=make(mode,data).cuda()
        self.init=checksum(self.net)
        self.lr=.0016 if mode=='toolVSS' else .0008
        self.opt=torch.optim.AdamW(self.net.parameters(),lr=self.lr,weight_decay=.01,fused=True)
        self.steps=0
        self.curve=[]
        self.rows=[]
        self.pending=None
        self.done=False
    def submit(self,pool):
        epoch=len(self.curve)+1
        path=self.root/str(epoch)
        path.mkdir(exist_ok=True)
        progress=path/'training.json'
        if progress.exists():
            r=json.loads(progress.read_text())
            assert r['spec']==self.spec and r['epoch']==epoch and r['initial']==self.init
            for key,f in [('weights','weights.safetensors'),('optimizer','optimizer.pt'),('archive','model.zip')]:
                if r[key]!=sha(path/f):raise ValueError('Checkpoint mismatch '+str(path/f))
            self.net.load_state_dict(load_file(path/'weights.safetensors'))
            self.opt.load_state_dict(torch.load(path/'optimizer.pt',map_location='cpu',weights_only=True))
            self.steps=r['updates']
            assert all(int(v['step'])==self.steps for v in self.opt.state.values())
        else:
            r=self.pass_once(epoch,path)
            durable(progress,lambda p:save(p,r))
        self.rows.append(r)
        self.pending=pool.submit(validate,r,path)
    def pass_once(self,epoch,path):
        order=self.data.order(False,epoch-1)
        objective=torch.zeros(4,device='cuda')
        n=turns=0
        t=time.monotonic()
        self.net.train()
        print('training',self.name,epoch,'start',self.steps,flush=True)
        import hashlib
        digest=hashlib.sha256()
        for i,batch in enumerate(order,1):
            digest.update(batch.astype('<i4').tobytes())
            self.steps+=1
            self.opt.param_groups[0]['lr']=self.lr*rate(self.steps,len(order))
            self.opt.zero_grad(set_to_none=True)
            v,stat,count=loss(self.net,self.data.batch(batch))
            v.backward()
            torch.nn.utils.clip_grad_norm_(self.net.parameters(),1.,error_if_nonfinite=True)
            self.opt.step()
            objective+=stat
            n+=count
            turns+=len(batch)
            if i%500==0:print('training',self.name,epoch,i,round(time.monotonic()-t,1),flush=True)
        a,b,h,q=objective.cpu().tolist()
        assert turns==904035 and self.steps==epoch*len(order)
        report=dict(spec=self.spec,initial=self.init,order=digest.hexdigest(),model=self.mode,variant=self.data.variant,
            epoch=epoch,turns=turns,updates=self.steps,lr=self.opt.param_groups[0]['lr'],decisions=n,
            loss=(a+b)/n,exact=int(q),seconds=time.monotonic()-t)
        durable(path/'weights.safetensors',lambda p:save_file(self.net.state_dict(),str(p)))
        durable(path/'optimizer.pt',lambda p:torch.save(self.opt.state_dict(),p))
        durable(path/'model.zip',lambda p:pack(self.net,self.data,p))
        report.update(weights=sha(path/'weights.safetensors'),optimizer=sha(path/'optimizer.pt'),archive=sha(path/'model.zip'))
        print('trained',self.name,epoch,report['loss'],round(report['seconds'],1),flush=True)
        return report
    def collect(self):
        score=self.pending.result()['groups']['all']['success']
        self.pending=None
        self.curve.append(score)
        if len(self.curve)>1 and self.curve[-1]<=self.curve[-2]:
            chosen=self.rows[-2]
            self.done=True
            self.summary=dict(model=self.name,selected=chosen['epoch'],weights=chosen['weights'],
                archive=chosen['archive'],curve=self.curve,total=20604,initial=self.init,
                orders=[r['order'] for r in self.rows],spec=self.spec)
            save(self.root/'selected.json',self.summary)
            print('selected',self.name,self.curve,flush=True)

def run(variant,seed=731):
    require_fit_checks()
    checks=json.loads((ROOT/'parity.json').read_text())
    assert {(x['variant'],x['mode']) for x in checks}=={(v,m) for v in ['control','separate','linked'] for m in SMALL}
    if variant=='twice':
        more=json.loads((ROOT/'twice-parity.json').read_text())
        assert {(x['variant'],x['mode']) for x in more}=={('twice',m) for m in SMALL}
    data=References(variant)
    fits=[Fit(mode,variant,seed,data) for mode in SMALL]
    if variant=='twice':
        for fit in fits:
            prior=json.loads((fit.root.parent/('linked-'+fit.mode)/'selected.json').read_text())
            assert prior['initial']==fit.init and prior['spec']['native']==fit.spec['native']
    # At most one CPU farm evaluates while the other model uses the GPU.
    with ThreadPoolExecutor(1) as pool:
        while not all(f.done for f in fits):
            for f in fits:
                if f.done:continue
                if f.pending:f.collect()
                if not f.done:f.submit(pool)
    a,b=[x.summary['orders'] for x in fits]
    assert all(i==j for i,j in zip(a,b))
    output=ROOT/(variant+('' if seed==731 else '-'+str(seed))+'.json')
    save(output,[x.summary for x in fits])
if __name__=='__main__':run(sys.argv[1],*map(int,sys.argv[2:]))
