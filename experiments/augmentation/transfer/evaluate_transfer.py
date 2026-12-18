"""Score independent reviewed sessions, paired on the same predeclared request IDs."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import zipfile

from admission import HERE, Cohort, read, sha, key, tags, disjoint, require, select
from intervals import summarize


def replay(groups, trial=None, *, own=False):
    """Keep the reference simulation outside both policies, even on context turns."""
    require(not own or trial,'Autonomous evaluation requires an exported model')
    if own:
        home = Path(os.environ['R']).parent/'compare/continued/verification/compare'
        args = [HERE.parents[1]/'references/runner.mjs',home]
    else:
        args = [HERE/'restored.mjs']
    commands = ['node',*args,json.dumps(trial)]
    results = {}
    with subprocess.Popen(commands,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as worker:
        try:
            for i in range(0,len(groups),8):
                batch = groups[i:i+8]
                print(json.dumps(dict(panel=False,groups=batch)),file=worker.stdin,flush=True)
                line = worker.stdout.readline()
                require(line,'Evaluation process did not finish this batch')
                for group,outputs in zip(batch,json.loads(line),strict=True):
                    for row,out in zip(group,outputs,strict=True):
                        require(key(row) not in results,'Duplicate prediction')
                        results[key(row)] = out
        finally:
            worker.stdin.close()
    require(worker.returncode==0,'Evaluation process failed')
    return results


def public_keys(groups):
    return {k:v['key'] for k,v in replay(groups).items()}


def checkpoint(folder, train, arm):
    record = read(folder/'training.json')
    path = (folder/'model.zip').resolve()
    with zipfile.ZipFile(path) as z:
        info = json.loads(z.read('manifest.json'))
    dataset = sha(Path(os.environ['R']).parent/'compare/typed/menu.json')
    require(info['dataset']==dataset and info['variant']==record['variant']==train.inputs['variant']
            and info['mode']==record['model'] and info['mode'] in ('toolVSS','wireVSS')
            and record['archive']==sha(path),'Checkpoint or menu mismatch')
    spec = record['spec']
    if 'arm' in spec:
        require(spec['arm']==arm and spec['data']==train.inputs['encoder'],'Different training selection')
    else:
        # Either continuation can retain the initial selected checkpoint.
        require('native' in spec and read(folder.parent/'selected.json')['archive']==record['archive'],
                'Unbound starting model')
    return dict(variant=info['variant'],dataset=dataset,path=str(path),sha256=record['archive']),record


def evaluate(panel, keys, retained, trial, which):
    own = replay(panel.groups,trial,own=True)
    restored = replay(panel.groups,trial)
    require(own.keys()==restored.keys()==keys.keys(),'Predictions differ in scope')
    for k,out in restored.items():
        require(out['key']==keys[k],'Reference world changed after admission')
        if k[1]==0:
            require(all(out[f]==own[k][f] for f in ('ok','calls','response','error')),
                    'First committed turn disagrees across protocols')
        if k in retained:
            retained[k][which+'_own'] = own[k]['ok']
            retained[k][which+'_restored'] = out['ok']


def save(path,data):
    with path.open('x') as f:
        print(json.dumps(data,ensure_ascii=False,indent=2),file=f)


def run(args):
    require(bool(args.base)==bool(args.candidate),'Supply both models or neither')
    train = Cohort(args.train,args.repo)
    panel = Cohort(args.eval,args.repo,transfer=True)
    disjoint(train,panel)
    labels = tags(args.tags,panel.report)
    training_keys = public_keys(train.groups)
    keys = public_keys(panel.groups)
    retained,overlap = select(train,training_keys,panel,keys,labels)
    args.out.mkdir(parents=True,exist_ok=False)
    save(args.out/'admission.json',dict(train=train.metadata,evaluation=panel.metadata,
         tags_sha256=sha(args.tags),overlap=overlap))
    print(json.dumps({**overlap,'excluded':len(overlap['excluded'])}),flush=True)
    if not args.base:
        return
    require(retained,'No disjoint supervised targets remain')
    models = [checkpoint(args.base,train,'original'),checkpoint(args.candidate,train,'simulated')]
    first,second = [record for _,record in models]
    require(first['model']==second['model'] and
            first['spec'].get('base',first['spec'])==second['spec'].get('base',second['spec']),
            'Architecture or original fit mismatch')
    meta = {}
    for name,(trial,record) in zip(('base','candidate'),models,strict=True):
        meta[name] = dict(model=record['model'],epoch=record['epoch'],arm=record['spec'].get('arm','initial'),
                          archive=trial['sha256'],dataset=trial['dataset'],variant=trial['variant'])
        evaluate(panel,keys,retained,trial,name)
    scores = list(retained.values())
    results = summarize(scores)
    save(args.out/'turns.json',scores)
    save(args.out/'scores.json',dict(models=meta,admission_sha256=sha(args.out/'admission.json'),
         turns_sha256=sha(args.out/'turns.json'),bootstrap=dict(seed=731,draws=5000,unit='session'),
         strict=results))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for dest in ('train','eval','tags','out'):
        p.add_argument('--'+dest,type=Path,required=True)
    p.add_argument('--repo',type=Path,default=Path('../sop-llm-dataset'))
    p.add_argument('--base',type=Path)
    p.add_argument('--candidate',type=Path)
    run(p.parse_args())
