"""Post-selection only. Use the same frozen traces to score each paired comparison."""
import argparse,json
from measure import OUT,R,digest,selected,paired,trial_run,save

def load(file):
    return json.loads(file.read_text())

def short(groups):
    return {k:[groups[k]['success'],groups[k]['total']] for k in ('draw','dialog','ordinary','all','paired') if k in groups}

def verified(folder):
    meta=load(folder/'selected.json')
    curve=[]
    for epoch,n in enumerate(meta['curve'],1):
        f=folder/str(epoch)
        tr=load(f/'training.json')
        dev=load(f/'development.json')
        assert tr['order']==meta['orders'][epoch-1] and tr['spec']==meta['spec']
        for name,path in [('optimizer','optimizer.pt'),('weights','weights.safetensors'),('archive','model.zip')]:
            assert digest(f/path)==tr[name]
        assert dev['groups']['all']['total']==20604 and dev['groups']['all']['success']==n
        curve.append(dict(epoch=epoch,archive=tr['archive'],order=tr['order'],**short(dev['groups'])))
    frontier=[x['epoch'] for x in curve if not any(
        all(y[k][0]>=x[k][0] for k in ('dialog','draw')) and any(y[k][0]>x[k][0] for k in ('dialog','draw'))
        for y in curve)]
    return dict(selected=meta['selected'],curve=curve,frontier=frontier,seed=meta['spec']['seed'],
                initial=meta['initial'],dataset=meta['spec']['native']['dataset'])

def run(stem,seed,workers,checks):
    name=stem+'-'+str(seed)
    variant,model=stem.split('-')
    trial,root=selected(stem,seed)
    details=verified(root.parent)
    where=R/f'final-{seed}'
    dest=OUT/'round'
    dest.mkdir(exist_ok=True)
    reference=root/'development.jsonl'
    print(stem,details['selected'],details['frontier'],flush=True)
    if variant!='control':
        _,base=selected('control-'+model,seed)
        initial=verified(base.parent)
        assert initial['dataset']==details['dataset']
        for a,b in zip(initial['curve'],details['curve']):
            assert a['order']==b['order']
        details['vs_control_dev']=paired(base/'development.jsonl',reference)
    save(dest/(name+'-selection.json'),details)
    for check in checks:
        target=dest/(name+'-'+check+'.json')
        split='test' if check=='test' else 'dev'
        opts=trial if check=='test' else dict(trial,control=check)
        path=trial_run(where,stem+'-'+check,opts,split,workers)
        results=load(path.with_suffix('.json'))
        if split=='dev':
            results['vs_unperturbed']=paired(reference,path,identity=variant!='control' and check in ('catalog','session'))
        else:
            for prior in ['control','separate','linked'][:['control','separate','linked','twice'].index(variant)]:
                old=where/(prior+'-'+model+'-test.jsonl')
                assert load(old.with_suffix('.json'))['archive']==selected(prior+'-'+model,seed)[0]['sha256']
                results['vs_'+prior]=paired(old,path,split)
        save(target,results)
        print(stem,check,short(results['groups']),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',choices=[v+'-'+m for v in ['control','separate','linked','twice'] for m in ['toolVSS','wireVSS']])
    p.add_argument('checks',nargs='+',choices=['test','rename','catalog','session'])
    p.add_argument('--seed',default=731,type=int)
    p.add_argument('--workers',default=6,type=int)
    args=p.parse_args()
    run(args.model,args.seed,args.workers,args.checks)
