"""Compare the two prespecified endpoints on the existing reviewed Sol panel."""
import json
import os
from pathlib import Path
import sys
import zipfile
from admission import Cohort, key, read, require, sha, tags
from evaluate_transfer import public_keys, evaluate, save
from intervals import summarize

ROOT = Path(os.environ['WORKDIR'])
PANEL = Path(os.environ['PANEL'])
TAGS = Path(os.environ['TAGS'])


def model_at(model, arm):
    folder = ROOT/'runs'/model/arm/'5'
    record = read(folder/'training.json')
    path = folder/'model.zip'
    dataset = sha(Path(os.environ['R']).parent/'compare/typed/menu.json')
    with zipfile.ZipFile(path) as z:
        info = json.loads(z.read('manifest.json'))
    require(record['spec']['arm']==arm and info['mode']==record['model']==model
            and info['variant']==record['variant']=='twice' and info['dataset']==dataset
            and record['archive']==sha(path),'Archive mismatch')
    return dict(variant='twice',dataset=dataset,path=str(path),sha256=record['archive']), record


def run(model):
    require(model in ('toolVSS','wireVSS'), 'Wrong architecture')
    panel = Cohort(PANEL, Path('../sop-llm-dataset'), transfer=True)
    labels = tags(TAGS,panel.report)
    keys = public_keys(panel.groups)
    targets = {}
    extra = read(ROOT/'multi-train.json')
    sessions = {g[-1]['session'] for g in extra}
    norm = lambda row:' '.join(row['text'].casefold().split())
    extra_texts = {norm(g[-1]) for g in extra}
    require(len(sessions)==436 and not sessions.intersection(s for s,t in panel.original.values()),
            'Shared multipart session')
    matched = 0
    for row in panel.targets():
        idx = key(row)
        sid, turn = panel.original[idx]
        matched += norm(row) in extra_texts
        targets[idx] = dict(session=sid,turn=turn,categories=labels[(sid,turn)])
    require(len(targets)==len({keys[k] for k in targets})==515 and
            len({r['session'] for r in targets.values()})==152, 'Panel changed')
    out = ROOT/('transfer-'+model)
    out.mkdir(exist_ok=False)
    save(out/'admission.json',dict(panel=panel.metadata,tags=sha(TAGS),
         multipart=sha(ROOT/'multi-train.json'),matching_multipart_text=matched))
    trials = [model_at(model,arm) for arm in ('original','retained')]
    a,b = [t[1] for t in trials]
    require(a['spec']['base']==b['spec']['base'] and
            all(a[k]==b[k] for k in ('initial','initial_steps','turns','order','updates')),
            'Runs are not paired')
    meta = {}
    for name,(trial,record) in zip(('base','candidate'),trials,strict=True):
        meta[name] = dict(model=model,arm=record['spec']['arm'],archive=record['archive'])
        evaluate(panel,keys,targets,trial,name)
    verdicts = list(targets.values())
    save(out/'turns.json',verdicts)
    save(out/'scores.json',dict(models=meta,admission=read(out/'admission.json'),
         turns_sha256=sha(out/'turns.json'),bootstrap=dict(seed=731,draws=5000,unit='session'),
         strict=summarize(verdicts)))


if __name__=='__main__':
    run(sys.argv[1])
