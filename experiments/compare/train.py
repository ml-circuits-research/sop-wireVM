"""Launch the six wire fits, then one FunctionGemma fit on the selected observations."""
import sys, time, hashlib, base64
from functools import partial
import numpy as np
import torch
from recipes import *
from sampling import indices
from shared import require_fit_checks
from policies import EditorPolicy
from wire_fit import Data,loss,run
from circuits.lineage import lineage
from safetensors import safe_open

SMALL=('toolVSS','wireVSS')
ARMS=('baseline','typed','plain')
PASSES=3
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def signature(arm):
    return dict(**provenance(arm),training={str(p.relative_to(HERE.parents[1])):sha(p) for p in (
        HERE/'sampling.py',HERE/'train.py',*(HERE.parent/'editor'/k for k in
        ('policies.py','wire_fit.py','gemma_fit.py','gemma_data.py','bind.py')))})

def source(arm):
    folder=DEST/arm
    info=json.loads((folder/'prepared.json').read_text())
    if any(info[k]!=v for k,v in provenance(arm).items()):raise ValueError('Stale simulator')
    assert sha(folder/'menu.json')==info['menu']
    return info,json.loads((folder/'menu.json').read_text())['catalog']

def arrays(arm,name):
    info,menu=source(arm)
    f=DEST/arm/(name+'.npz')
    if sha(f)!=info['arrays'][f.name]:raise ValueError('Invalid arrays')
    with np.load(f,allow_pickle=False) as raw:d=dict(raw)
    assert str(d['digest'])==fingerprint()
    d['indices']=partial(indices,d['module'],d['weights'],d['dev'])
    return menu,d

def details(arm,mode,epochs,epoch):
    info,menu=source(arm)
    result=lineage(mode,epochs,epoch)
    result.update(comparison=signature(arm),prepared=info,operations=len(menu['ops'])-1)
    return dict(dataset=fingerprint(),epoch=str(epoch),lineage=json.dumps(result,sort_keys=True))

def selection(arm,mode):
    reports=[]
    n=19703 if arm=='baseline' else 20604
    for k in range(1,PASSES+1):
        stem=mode+f'-pass{k}'
        report=json.loads((DEST/arm/(stem+'-dev.json')).read_text())
        if (report['split']!='dev' or report['arm']!=arm or report['model']!=mode or
            report['epoch']!=k or report['weights']!=sha(DEST/arm/(stem+'.safetensors')) or
            report['scores']['all']['total']!=n):
            raise ValueError('Mismatched validation pass')
        reports.append(report)
    return max(reports,key=lambda r:r['scores']['all']['success'])

def released(arm,mode):
    stem='gemma' if mode=='toolLLM' else mode
    folder=DEST/arm
    rows=json.loads((folder/(stem+'-fit.json')).read_text())
    assert len(rows)==(1 if stem=='gemma' else PASSES)
    epoch=1 if stem=='gemma' else selection(arm,mode)['epoch']
    best=rows[epoch-1]
    if stem!='gemma':
        assert sha(folder/(stem+'.safetensors'))==selection(arm,mode)['weights']
    with safe_open(folder/(stem+'.safetensors'),framework='pt') as f:
        if f.metadata()!=details(arm,mode,len(rows),best['epoch']):raise ValueError('Unmatched fit')
    return best

class Comparison(Data):
    def __init__(self,menu,d):
        self.indices=d.get('indices',self.indices)
        self.load_arrays(d,len(menu['public']))
        assert self.gold.shape[1]==3+max(map(len,menu['slots']))
        assert self.lens.max()<=menu['positions'] and self.actions.min()>=2
        assert len(self.lens)==len(self.actions)

def checksum(model):
    h=sha256()
    for p in model.parameters():h.update(p.detach().view(torch.uint8).cpu().numpy())
    return h.hexdigest()

def smoke(arm):
    from prepare import init,request,work,worker_codec
    import prepare
    from gemma_fit import foundation_model,calculate
    init(arm)
    cfg=request(None)
    c=cfg['catalog']
    # One batch of actual public training episodes plus every new source family.
    common=next(batches_of_sessions((g for g in episodes(('train',)) if not any(map(reserved,g))),128))
    if arm!='baseline':
        unique={}
        for g in supplements(cfg['stamps'],('train',)):
            unique.setdefault(g[0]['module'],g)
        common.extend(unique.values())
    rep,t,p,n=work(common)
    prepare.child.stdin.close()
    assert prepare.child.wait()==0
    raw=[bytes(13)]+[base64.b64decode(x) for x in cfg['constants']+rep['bank']]
    size=np.array([(len(b)-1)//12 for b in raw])
    keys=np.frombuffer(b''.join(b[1:] for b in raw),dtype='<u4').reshape(-1,3)
    lens=np.asarray(rep['lens'])
    dev=np.zeros(len(lens),bool)
    d=dict(digest=fingerprint(),dev=dev,lens=lens,wire=np.array(rep['wires'])+1+len(c['public']),
           gold=np.array(rep['gold']),types=np.array([b[0] for b in raw]),sizes=size,features=keys)
    data=Comparison(c,d)
    result=dict(signature=signature(arm),operations=len(c['ops'])-1,turns=len(lens),
        actions=len(d['gold']),four=int((d['gold'][:,6]>=0).sum()) if d['gold'].shape[1]>6 else 0,models={})
    if arm!='baseline':assert result['four']>0
    with torch.no_grad():
        for mode in SMALL:
            torch.manual_seed(731)
            m=EditorPolicy(mode,catalog=c).cuda().eval()
            before=checksum(m)
            v=loss(m,data.batch(np.arange(len(lens))))[0].item()
            assert np.isfinite(v) and before==checksum(m)
            result['models'][mode]=dict(sha256_before_and_after=before,loss=v)
        if arm!='baseline':
            lang=dict(prefix=np.asarray(p),tokens=np.asarray(t),offsets=np.cumsum([0,*n]))
            m=foundation_model().eval()
            before=checksum(m)
            value,count=calculate(m,lang,np.arange(len(lens)),False)
            assert torch.isfinite(value) and count>0 and before==checksum(m)
            result['models']['toolLLM']=dict(sha256_before_and_after=before,loss=value.item(),targets=count)
    print(result,flush=True)
    (DEST/(arm+'-check.json')).write_text(json.dumps(result,indent=2)+'\n')

def select():
    scores={}
    for arm in ARMS[1:]:
        scores[arm]={}
        for name in SMALL:
            released(arm,name)
            row=selection(arm,name)['scores']['all']
            scores[arm][name]=row['success']/row['total']
    winner=max(scores,key=lambda k:(sum(scores[k].values()),k=='plain'))
    result=dict(scores=scores,winner=winner)
    (DEST/'choice.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)
    return winner

def train(arm):
    require_fit_checks()
    for item in ARMS:
        assert json.loads((DEST/(item+'-check.json')).read_text())['signature']==signature(item)
    if arm=='language':
        from gemma_fit import train as tune
        arm=select()
        assert not (DEST/arm/'gemma-fit.json').exists()
        menu,data=arrays(arm,'language')
        assert menu['languageTokens']==4096
        tune(1,data,folder=DEST/arm,metadata=partial(details,arm))
    else:
        assert arm in ARMS
        menu,raw=arrays(arm,'wire')
        data=Comparison(menu,raw)
        for mode in SMALL:
            history=DEST/arm/(mode+'-fit.json')
            if history.exists() and len(json.loads(history.read_text()))==PASSES:
                for ep in range(1,PASSES+1):
                    with safe_open(DEST/arm/f'{mode}-pass{ep}.safetensors',framework='pt') as checkpoint:
                        assert checkpoint.metadata()==details(arm,mode,PASSES,ep)
                continue
            run(mode,PASSES,data,catalog=menu,folder=DEST/arm,metadata=partial(details,arm),keep_passes=True)
if __name__=='__main__':
    if sys.argv[1]=='check':
        for label in ARMS:smoke(label)
    else:train(sys.argv[1])
